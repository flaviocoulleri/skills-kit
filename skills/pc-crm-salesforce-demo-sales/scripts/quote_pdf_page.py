"""Put a client's quote PDF button on the Quote record page, visible only when Quote.PDF__c = <value>.

Every client gets its own LWC (quotePdfDownloadButton<Suffix>, built by pc-crm-salesforce-quote-pdf-builder).
They all live on the same Quote page, each with a visibility filter on the PDF__c field, so a Quote only
shows the button of the client whose name is in its PDF field. This script does, in one go:
  1. checks the LWC exists in the org;
  2. retrieves the FlexiPage, adds the component at the top of the region that already holds the other
     PDF buttons (sidebar on "Quote - Default"; falls back to sidebar, then main) with
     the rule {!Record.PDF__c} EQUAL <value> — or, if the component is already on the page, only
     rewrites its rule (idempotent, never duplicates it);
  3. deploys the page;
  4. writes PDF__c = <value> on the given Quotes (the run's quote, and optionally every Quote of the account).

Usage:
  python quote_pdf_page.py --org demos2026 --component quotePdfDownloadButtonHunter --value Hunter
                           [--quote 0Q0...] [--account 001...] [--page SDO_Sales_Quote_Default] [--dry-run]
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from replicate_to_coworker import Org

sys.stdout.reconfigure(encoding='utf-8')
DEFAULT_PAGE = 'SDO_Sales_Quote_Default'   # "Quote - Default", assigned in Sales Console (chosen by the user 2026-10-08)
FIELD = 'PDF__c'


def sf(cmd, cwd=None):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8', cwd=cwd)
    out = r.stdout or ''
    try:
        return json.loads(out[out.find('{'):])
    except ValueError:
        raise RuntimeError(f'{cmd}\n{out[-800:]}\n{(r.stderr or "")[-800:]}')


def esc(v):
    return v.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def rule_xml(value, ind):
    return (f'{ind}<visibilityRule>\n{ind}    <criteria>\n{ind}        <leftValue>{{!Record.{FIELD}}}</leftValue>\n'
            f'{ind}        <operator>EQUAL</operator>\n{ind}        <rightValue>{esc(value)}</rightValue>\n'
            f'{ind}    </criteria>\n{ind}</visibilityRule>\n')


def patch(xml, comp, value):
    """Returns (new_xml, action). Text-level edit so the rest of the page stays byte-identical."""
    block = re.search(rf'([ \t]*)<componentInstance>(?:(?!</componentInstance>).)*?<componentName>{re.escape(comp)}</componentName>.*?</componentInstance>', xml, re.S)
    if block:
        b, ind = block.group(0), block.group(1) + '    '
        b2 = re.sub(r'[ \t]*<visibilityRule>.*?</visibilityRule>\n?', '', b, flags=re.S)
        b2 = b2.replace(f'{block.group(1)}</componentInstance>', rule_xml(value, ind) + f'{block.group(1)}</componentInstance>')
        return xml.replace(b, b2), 'updated-rule' if b2 != b else 'unchanged'
    regions = {m.group(2): m for m in re.finditer(r'<flexiPageRegions>((?:(?!<flexiPageRegions>).)*?)<name>([^<]+)</name>\s*<type>Region</type>', xml, re.S)}
    # same region as the other clients' PDF buttons, else top of the sidebar, else top of main
    reg = next((m for m in regions.values() if '<componentName>quotePdfDownloadButton' in m.group(1)), None) \
        or regions.get('sidebar') or regions.get('main')
    if not reg or '<itemInstances>' not in reg.group(0):
        raise RuntimeError('no sidebar/main region with components found in the page')
    i = reg.start() + reg.group(0).index('<itemInstances>')
    ind = '        '
    item = (f'<itemInstances>\n{ind}    <componentInstance>\n{ind}        <componentName>{comp}</componentName>\n'
            f'{ind}        <identifier>c_{comp}</identifier>\n' + rule_xml(value, ind + '        ') +
            f'{ind}    </componentInstance>\n{ind}</itemInstances>\n{ind}')
    return xml[:i] + item + xml[i:], 'added'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', default='demos2026')
    ap.add_argument('--component', required=True, help='LWC bundle name, e.g. quotePdfDownloadButtonHunter')
    ap.add_argument('--value', required=True, help='Value of Quote.PDF__c that shows the button, e.g. Hunter')
    ap.add_argument('--page', default=DEFAULT_PAGE)
    ap.add_argument('--quote', action='append', default=[], help='Quote Id to stamp with PDF__c (repeatable)')
    ap.add_argument('--account', help='also stamp every Quote of this Account')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    res = {'component': a.component, 'value': a.value, 'page': a.page, 'errors': []}

    o = Org(a.org)
    if not o.call('GET', f"/tooling/query?q=SELECT+Id+FROM+LightningComponentBundle+WHERE+DeveloperName='{a.component}'").get('records'):
        res['errors'].append(f'LWC {a.component} not deployed in {a.org} — run pc-crm-salesforce-quote-pdf-builder first')
        print(json.dumps(res, ensure_ascii=False, indent=2)); return 1

    tmp = tempfile.mkdtemp(prefix='qpdfpage_')
    try:
        os.makedirs(os.path.join(tmp, 'force-app'))
        json.dump({'packageDirectories': [{'path': 'force-app', 'default': True}], 'sourceApiVersion': '62.0'},
                  open(os.path.join(tmp, 'sfdx-project.json'), 'w'))
        sf(f'sf project retrieve start -o "{a.org}" -m "FlexiPage:{a.page}" --json', cwd=tmp)
        p = os.path.join(tmp, 'force-app', 'main', 'default', 'flexipages', f'{a.page}.flexipage-meta.xml')
        if not os.path.exists(p):
            raise RuntimeError(f'FlexiPage {a.page} not found in {a.org}')
        xml = open(p, encoding='utf-8').read()
        # live describe, not the 7-day schema cache: the field may be newer than the cache
        if FIELD not in {f['name'] for f in o.call('GET', '/sobjects/Quote/describe').get('fields', [])}:
            res['errors'].append(f'Quote.{FIELD} does not exist in {a.org}')
            print(json.dumps(res, ensure_ascii=False, indent=2)); return 1
        new, res['page_action'] = patch(xml, a.component, a.value)
        if a.dry_run:
            res['preview'] = new[max(0, new.find(a.component) - 200): new.find(a.component) + 600]
        elif res['page_action'] != 'unchanged':
            open(p, 'w', encoding='utf-8', newline='\n').write(new)
            d = sf(f'sf project deploy start -o "{a.org}" -m "FlexiPage:{a.page}" --json --wait 10', cwd=tmp)
            r = d.get('result') or {}
            if d.get('status') != 0 or not r.get('success', False):
                res['errors'].append(f"deploy failed: {json.dumps(r.get('details', {}).get('componentFailures') or d.get('message'), ensure_ascii=False)[:600]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    qids = list(a.quote)
    if a.account:
        qids += [q['Id'] for q in o.q(f"SELECT Id FROM Quote WHERE AccountId = '{a.account}'")]
    qids = list(dict.fromkeys(qids))
    res['quotes_stamped'] = []
    for qid in qids:
        if a.dry_run:
            res['quotes_stamped'].append(qid); continue
        r = o.call('PATCH', f'/sobjects/Quote/{qid}', {FIELD: a.value})
        (res['errors'].append(f'{qid}: {r}') if r else res['quotes_stamped'].append(qid))
    res['links'] = [f'{o.light}/lightning/r/Quote/{q}/view' for q in res['quotes_stamped']]
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 1 if res['errors'] else 0


if __name__ == '__main__':
    sys.exit(main())
