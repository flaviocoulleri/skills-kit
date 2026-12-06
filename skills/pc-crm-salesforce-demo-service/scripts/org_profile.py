"""Service Cloud org profile: everything Fase 2 needs, in one cached JSON.

Usage:
  python org_profile.py --org demos2026             # compact summary (refreshes cache if >7 days old)
  python org_profile.py --org demos2026 --refresh   # force refresh
  python org_profile.py --org demos2026 --kb "garantia,turnos"   # search published Knowledge articles to reuse

Cache: ../cache/<alias>.json — createable fields (label/type/required/picklist) per object, Case record types,
SLA processes, business hours, Case queues, Service Cloud users, active messaging channels, macros, quick text,
Service Console app, running-user permissions (Knowledge User / Service Cloud User) and published articles.
"""
import argparse, datetime, json, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(__file__))
from sf_org import Org, CACHE_DIR

OBJECTS = ['Contact', 'Case', 'Entitlement', 'Knowledge__kav', 'CaseArticle', 'MessagingEndUser', 'MessagingSession',
           'ConversationEntry', 'EmailMessage', 'CaseComment', 'Task', 'QuickText',
           'Incident', 'CaseRelatedIssue', 'Swarm', 'SwarmMember', 'VoiceCall', 'SurveyInvitation', 'SurveySubject',
           'ContactRequest', 'ReturnOrder', 'ReturnOrderLineItem']
KEY_PICKLISTS = {'Case': ['Status', 'Origin', 'Priority', 'Type', 'Reason'], 'Entitlement': ['Type'],
                 'Task': ['Type', 'Status'], 'MessagingSession': ['Status', 'AgentType'], 'QuickText': ['Category', 'Channel'],
                 'Incident': ['Status', 'Impact', 'Urgency', 'Priority', 'Category', 'Type'],
                 'ContactRequest': ['RequestReason', 'Status'], 'ReturnOrder': ['Status'],
                 'ReturnOrderLineItem': ['ReasonForReturn', 'ProcessingPlan', 'RepaymentMethod']}


def build(alias):
    o = Org(alias)
    prof = {'alias': alias, 'instance': o.inst, 'lightning': o.light, 'user': o.user,
            'generated': datetime.datetime.now().isoformat(timespec='seconds'), 'objects': {}}
    for obj in OBJECTS:
        d = o.call('GET', f'/sobjects/{obj}/describe')
        if not isinstance(d, dict) or 'fields' not in d:
            prof['objects'][obj] = None
            continue
        fs = {}
        for f in d['fields']:
            if not f.get('createable'):
                continue
            e = {'l': f['label'], 't': f['type']}
            if not f.get('nillable') and not f.get('defaultedOnCreate') and f['type'] != 'boolean':
                e['req'] = 1
            if f['type'] in ('string', 'textarea', 'phone', 'email', 'url') and f.get('length'):
                e['len'] = f['length']
            if f.get('picklistValues'):
                e['pl'] = [p['value'] for p in f['picklistValues'] if p.get('active')]
                if f.get('restrictedPicklist'):
                    e['restricted'] = 1
            fs[f['name']] = e
        prof['objects'][obj] = {'createable': d.get('createable'), 'fields': fs,
                                'rt': {r['developerName']: r['recordTypeId'] for r in d.get('recordTypeInfos', [])
                                       if r.get('active') and not r.get('master')}}
    q = o.q
    me = q(f"SELECT Id, Name, UserPermissionsKnowledgeUser, UserPermissionsSupportUser FROM User WHERE Username='{o.user}'")[0]
    prof['me'] = {'id': me['Id'], 'name': me['Name'], 'knowledge_user': me['UserPermissionsKnowledgeUser'],
                  'service_user': me['UserPermissionsSupportUser']}
    prof['sla'] = [{'id': r['Id'], 'n': r['Name']} for r in q("SELECT Id, Name FROM SlaProcess WHERE IsActive=true AND SobjectType='Case'")]
    prof['business_hours'] = [{'id': r['Id'], 'n': r['Name'], 'default': r['IsDefault']}
                              for r in q('SELECT Id, Name, IsDefault FROM BusinessHours WHERE IsActive=true')]
    prof['queues'] = [{'id': r['QueueId'], 'dev': r['Queue']['DeveloperName'], 'n': r['Queue']['Name']}
                      for r in q("SELECT QueueId, Queue.DeveloperName, Queue.Name FROM QueueSobject WHERE SobjectType='Case'")]
    prof['agents'] = [{'id': r['Id'], 'n': r['Name'], 'profile': (r.get('Profile') or {}).get('Name')}
                      for r in q("SELECT Id, Name, Profile.Name FROM User WHERE IsActive=true AND UserType='Standard' "
                                 "AND UserPermissionsSupportUser=true ORDER BY Name")]
    prof['channels'] = [{'id': r['Id'], 'dev': r['DeveloperName'], 'type': r['MessageType']}
                        for r in q("SELECT Id, DeveloperName, MessageType FROM MessagingChannel WHERE IsActive=true "
                                   "AND MessageType IN ('WhatsApp','EmbeddedMessaging')")]
    prof['service_channels'] = {r['RelatedEntity']: r['Id'] for r in q('SELECT Id, RelatedEntity FROM ServiceChannel')}
    prof['macros'] = [r['Name'] for r in q('SELECT Name FROM Macro ORDER BY Name')]
    prof['quicktext'] = [r['Name'] for r in q('SELECT Name FROM QuickText ORDER BY Name LIMIT 50')]
    apps = q("SELECT DurableId, DeveloperName, Label FROM AppDefinition WHERE UiType='Lightning' AND NavType='Console'")
    prof['console_apps'] = [{'id': a['DurableId'], 'dev': a['DeveloperName'], 'n': a['Label']} for a in apps]
    # Service Cloud Voice: se copia el call center / línea de la llamada más reciente (VoiceCall exige CallCenterId + VendorType)
    # (preferir una llamada atendida por humano: VendorType ContactCenter, no VirtualVoiceAgent)
    vsel = "SELECT CallCenterId, VendorType, ToPhoneNumber FROM VoiceCall WHERE CallCenterId != null AND CallType='Inbound' "
    vc = q(vsel + "AND VendorType='ContactCenter' ORDER BY CreatedDate DESC LIMIT 1") or q(vsel + 'ORDER BY CreatedDate DESC LIMIT 1')
    prof['voice'] = {'call_center': vc[0]['CallCenterId'], 'vendor': vc[0]['VendorType'], 'to': vc[0]['ToPhoneNumber']} if vc else None
    prof['surveys'] = [{'id': r['Id'], 'n': r['Name']} for r in q('SELECT Id, Name FROM Survey WHERE ActiveVersionId != null ORDER BY Name')]
    prof['networks'] = [{'id': r['Id'], 'n': r['Name']} for r in q("SELECT Id, Name FROM Network WHERE Status='Live' ORDER BY Name")]
    prof['bots'] = [r['MasterLabel'] for r in q('SELECT MasterLabel FROM BotDefinition ORDER BY MasterLabel')]
    prof['service_planner_users'] = [r['Assignee']['Name'] for r in q(
        "SELECT Assignee.Name FROM PermissionSetAssignment WHERE PermissionSet.Name='ServicePlannerUser' AND Assignee.IsActive=true")]
    try:
        prof['articles'] =[{'id': r['Id'], 'ka': r['KnowledgeArticleId'], 't': r['Title'], 'lang': r['Language']}
                            for r in q("SELECT Id, KnowledgeArticleId, Title, Language FROM Knowledge__kav "
                                       "WHERE PublishStatus='Online' AND IsLatestVersion=true")]
    except RuntimeError:
        prof['articles'] = []
    os.makedirs(CACHE_DIR, exist_ok=True)
    json.dump(prof, open(os.path.join(CACHE_DIR, f'{alias}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    return prof


def load(alias, refresh=False, max_days=7):
    p = os.path.join(CACHE_DIR, f'{alias}.json')
    if not refresh and os.path.exists(p):
        prof = json.load(open(p, encoding='utf-8'))
        fresh = (datetime.datetime.now() - datetime.datetime.fromisoformat(prof['generated'])).days < max_days
        # a cache written by an older version of this script lacks objects/keys added later: rebuild it
        if fresh and all(o in prof['objects'] for o in OBJECTS) and 'voice' in prof:
            return prof
    return build(alias)


def summary(prof):
    me = prof['me']
    print(f"ORG {prof['alias']} {prof['instance']} | cache {prof['generated']}")
    print(f"RUNNING USER {me['name']} ({me['id']}) | Knowledge User={me['knowledge_user']} | Service Cloud User={me['service_user']}")
    for obj, keys in KEY_PICKLISTS.items():
        od = prof['objects'].get(obj)
        if not od:
            print(f'{obj}: NOT AVAILABLE')
            continue
        parts = [f"{k}={od['fields'][k]['pl']}" for k in keys if k in od['fields'] and od['fields'][k].get('pl')]
        print(f"{obj}: RT={list(od['rt'])} | " + ' | '.join(parts))
    kav = prof['objects'].get('Knowledge__kav')
    print(f"KNOWLEDGE: RT={list((kav or {}).get('rt', {}))} | createable by running user={bool(kav and kav['createable'])} | "
          f"{len(prof['articles'])} published — search with --kb")
    print('SLA PROCESSES:', [s['n'] for s in prof['sla']])
    print('BUSINESS HOURS:', [b['n'] + (' (default)' if b['default'] else '') for b in prof['business_hours']])
    print('CASE QUEUES:', [q['dev'] for q in prof['queues']])
    print('SERVICE AGENTS:', [f"{a['n']} [{a['profile']}]" for a in prof['agents']][:25])
    print('MESSAGING CHANNELS:', [f"{c['dev']} ({c['type']})" for c in prof['channels']])
    print('MACROS:', prof['macros'])
    print('QUICK TEXT:', len(prof['quicktext']), '|', prof['quicktext'][:10])
    print('CONSOLE APPS:', [f"{a['n']} ({a['dev']})" for a in prof['console_apps']])
    case_f = (prof['objects'].get('Case') or {}).get('fields', {})
    print(f"AUDIT FIELDS (backdate CreatedDate): {'yes' if 'CreatedDate' in case_f else 'no'} | "
          f"VOICE: {prof.get('voice') or 'no VoiceCall to copy'} | SURVEYS: {[s['n'] for s in prof.get('surveys', [])][:8]}")
    print('AGENTFORCE / BOTS:', prof.get('bots', [])[:25])
    print('SERVICE ASSISTANT (ServicePlannerUser):', prof.get('service_planner_users', []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--refresh', action='store_true')
    ap.add_argument('--kb', help='comma-separated keywords to search published article titles')
    a = ap.parse_args()
    prof = load(a.org, a.refresh)
    if a.kb:
        kws = [k.strip().lower() for k in a.kb.split(',') if k.strip()]
        for e in [x for x in prof['articles'] if any(k in x['t'].lower() for k in kws)][:40]:
            print(f"{e['id']} | {e['t']} | {e['lang']}")
        return
    summary(prof)


if __name__ == '__main__':
    main()
