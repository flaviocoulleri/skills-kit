"""Arma (o actualiza) una demo de Tableau Next a partir de un archivo de configuración.

Uso:
  python tn_build.py --config <ruta>/tn_config.py --steps spec
  python tn_build.py --config <ruta>/tn_config.py --steps data,model,viz,dash   (o --steps all)
  python tn_build.py --config ... --steps viz --only FIN_,VEN_KPI     (solo vizzes cuyo sufijo empieza así)
  python tn_build.py --config ... --steps data --reload               (borra y recarga los registros)

Pasos:
  spec  -> imprime los nombres API de campos por objeto (para escribir CALCS/VIZ del config)
  data  -> objetos custom + permisos + carga Bulk + data streams + espera de ingesta
  model -> modelo semántico + medidas calculadas + workspace
  viz   -> visualizaciones (POST o PATCH)
  dash  -> dashboards (POST o PATCH)
Todos los pasos son idempotentes.
"""
import argparse, importlib.util, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tn_engine as E  # noqa: E402
from sfdc import Org, log  # noqa: E402


def load_cfg(path):
    spec = importlib.util.spec_from_file_location('tn_config', path)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True)
    ap.add_argument('--steps', default='all')
    ap.add_argument('--only', default='')
    ap.add_argument('--reload', action='store_true')
    a = ap.parse_args()
    cfg = load_cfg(a.config)
    steps = ['data', 'model', 'viz', 'dash'] if a.steps == 'all' else a.steps.split(',')
    spec = E.build_spec(cfg)
    if 'spec' in steps:
        for o, v in spec.items():
            print(f"\n{o} -> objeto semántico '{v['sdo']}' ({v['rows']} filas)")
            for f in v['fields']:
                print(f"   {f['api']:<28} {f['type']:<8} <- {f['col']}")
        return
    org = Org(getattr(cfg, 'ORG', 'demos2026'))
    log('org', org.instance)
    if 'data' in steps:
        E.step_objects(org, cfg, spec)
        E.step_perms(org, cfg, spec)
        E.step_load(org, cfg, spec, a.reload)
        E.step_streams(org, cfg, spec)
        E.wait_ingest(org, spec)
    if 'model' in steps:
        mid = E.step_model(org, cfg, spec)
        E.step_workspace(org, cfg, mid)
    V = cfg.visualizations(cfg) if ('viz' in steps or 'dash' in steps) else []
    if 'viz' in steps:
        only = [x for x in a.only.split(',') if x]
        res = [E.post_viz(org, b) for b in V if not only or any(b['name'].startswith(f'{cfg.PREFIX}_{x}') for x in only)]
        log(f'visualizaciones OK {sum(res)}/{len(res)}')
    if 'dash' in steps:
        labels = {b['name']: b['label'] for b in V}
        res = [E.post_dash(org, E.build_dash(cfg, k, d, labels)) for k, d in cfg.DASHBOARDS.items()]
        log(f'dashboards OK {sum(res)}/{len(res)}')
        base = org.lightning + '/tableau'
        print(f"\nWorkspace: {base}/workspace/{cfg.WORKSPACE['name']}/view")
        for d in cfg.DASHBOARDS.values():
            print(f"{d['label']}: {base}/dashboard/{d['name']}/view")


if __name__ == '__main__':
    main()
