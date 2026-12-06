// Generic scenario loader for pc-crm-salesforce-demo-automotive-builder.
// demo.py replaces the PAYLOAD token below with the JSON batch (escaped for an Apex string
// literal) and runs this file with `sf apex run`. Do not edit per scenario.
// Payload: { refs: {key: id}, records: [ {key, sobject, id?, updateRef?, fields, updateFields?, types, optionalFields?, match?, restore?, runThen?, then?: [{fields, types}]} ], cleanup: [soql] }
// Values starting with '@key' resolve to the Id of that key; '@key.Field' to a field of that record.
// Output lines (USER_DEBUG): RESULT_ID:key=sobject=id=mode, RESTORE:key=json, FAIL key: ..., SUMMARY ..., INFO_...
public class L {
    public Map<String, Id> refs;
    Map<String, Object> fieldCache = new Map<String, Object>();
    Map<String, Schema.SObjectType> gd = Schema.getGlobalDescribe();
    public Integer ok = 0;
    public Integer fail = 0;
    public Database.DMLOptions dml = new Database.DMLOptions();
    public L(Map<String, Id> r) {
        refs = r;
        dml.OptAllOrNone = false;
        dml.DuplicateRuleHeader.AllowSave = true;      // datos de demo: no frenar por reglas de duplicados
    }
    public Object resolve(Object v) {
        if (!(v instanceof String)) return v;
        String s = (String) v;
        if (s == '$me') return UserInfo.getUserId();
        if (!s.startsWith('@')) return v;
        String k = s.substring(1);
        String f = null;
        if (k.contains('.')) { f = k.substringAfter('.'); k = k.substringBefore('.'); }
        Id i = refs.get(k);
        if (i == null) { throw new IllegalArgumentException('referencia sin resolver ' + s); }
        if (f == null) return i;
        String ck = i + '.' + f;
        if (!fieldCache.containsKey(ck)) {
            String ob = i.getSObjectType().getDescribe().getName();
            List<SObject> r = Database.query('SELECT ' + f + ' FROM ' + ob + ' WHERE Id = :i');
            fieldCache.put(ck, r.isEmpty() ? null : r[0].get(f));
        }
        return fieldCache.get(ck);
    }
    public String subst(String q) {
        Matcher m = Pattern.compile('@([A-Za-z0-9_]+)').matcher(q);
        String out = '';
        Integer last = 0;
        while (m.find()) {
            Id i = refs.get(m.group(1));
            out += q.substring(last, m.start()) + (i == null ? '\'000000000000000\'' : '\'' + i + '\'');
            last = m.end();
        }
        return out + q.substring(last);
    }
    public Object conv(Object v, String t) {
        if (v == null) return null;
        if (t == 'date') return Date.valueOf((String) v);
        if (t == 'datetime') return (Datetime) JSON.deserialize('"' + (String) v + '"', Datetime.class);
        if (t == 'decimal') return Decimal.valueOf(String.valueOf(v));
        if (t == 'int') return Integer.valueOf(String.valueOf(v));
        if (t == 'bool') return (Boolean) v;
        if (t == 'base64') return EncodingUtil.base64Decode((String) v);
        return String.valueOf(v);
    }
    // Campos opcionales ('?Campo' en el JSON) del registro en curso: si su @referencia no se
    // resuelve (el registro apuntado fallo u se omitio), se omite el campo en vez de fallar todo.
    public Set<String> opt = new Set<String>();
    public String curKey;
    public SObject build(String obj, Id existingId, Map<String, Object> fields, Map<String, Object> types) {
        SObject so = existingId == null ? gd.get(obj).newSObject() : gd.get(obj).newSObject(existingId);
        for (String f : fields.keySet()) {
            Object v;
            try {
                v = resolve(fields.get(f));
            } catch (IllegalArgumentException e) {
                if (!opt.contains(f)) throw e;
                System.debug('INFO_SKIP_OPTIONAL:' + curKey + '.' + f + ' (' + e.getMessage() + ')');
                continue;
            }
            so.put(f, conv(v, types == null ? null : (String) types.get(f)));
        }
        return so;
    }
    public String errs(List<Database.Error> es) {
        String s = '';
        for (Database.Error e : es) s += e.getStatusCode() + ' ' + e.getMessage() + ' ' + e.getFields() + '; ';
        return s;
    }
}

String P = '/*PAYLOAD*/';
Map<String, Object> pl = (Map<String, Object>) JSON.deserializeUntyped(P);
Map<String, Id> refs = new Map<String, Id>();
Map<String, Object> rr = (Map<String, Object>) pl.get('refs');
for (String k : rr.keySet()) refs.put(k, (Id) (String) rr.get(k));
L l = new L(refs);

for (Object o : (List<Object>) pl.get('records')) {
    Map<String, Object> r = (Map<String, Object>) o;
    String key = (String) r.get('key');
    String obj = (String) r.get('sobject');
    Id exId = r.get('id') == null ? null : (Id) (String) r.get('id');
    Map<String, Object> types = (Map<String, Object>) r.get('types');
    l.curKey = key;
    l.opt = new Set<String>();
    if (r.get('optionalFields') != null) for (Object ofl : (List<Object>) r.get('optionalFields')) l.opt.add((String) ofl);
    try {
        if (r.get('updateRef') != null) exId = (Id) l.resolve(r.get('updateRef'));
        if (exId == null && r.get('match') != null) {
            List<SObject> m = Database.query(l.subst((String) r.get('match')));
            if (!m.isEmpty()) { exId = m[0].Id; System.debug('INFO_MATCH:' + key + '=' + exId); }
        }
        Map<String, Object> fields = (Map<String, Object>) (exId == null ? r.get('fields') : r.get('updateFields'));
        if (exId != null && r.get('restore') == true && fields != null && !fields.isEmpty()) {
            List<String> fl = new List<String>(fields.keySet());
            Id rid = exId;
            SObject cur = Database.query('SELECT ' + String.join(fl, ',') + ' FROM ' + obj + ' WHERE Id = :rid');
            Map<String, Object> orig = new Map<String, Object>();
            for (String f : fl) orig.put(f, cur.get(f));
            System.debug('RESTORE:' + key + '=' + JSON.serialize(orig));
        }
        Database.SaveResult sr = null;
        if (exId == null) sr = Database.insert(l.build(obj, null, fields, types), l.dml);
        else if (fields != null && !fields.isEmpty()) sr = Database.update(l.build(obj, exId, fields, types), l.dml);
        if (sr != null && !sr.isSuccess()) {
            l.fail++;
            System.debug('FAIL ' + key + ' (' + obj + '): ' + l.errs(sr.getErrors()));
            if (exId != null) refs.put(key, exId);
            continue;
        }
        Id rid = sr == null ? exId : sr.getId();
        l.ok++;
        refs.put(key, rid);
        System.debug('RESULT_ID:' + key + '=' + obj + '=' + rid + '=' + (exId == null ? 'insert' : (sr == null ? 'kept' : 'update')));
        if (r.get('runThen') == true && r.get('then') != null) {
            Integer n = 0;
            for (Object t : (List<Object>) r.get('then')) {
                n++;
                Map<String, Object> tm = (Map<String, Object>) t;
                Database.SaveResult ur = Database.update(l.build(obj, rid, (Map<String, Object>) tm.get('fields'), (Map<String, Object>) tm.get('types')), false);
                if (!ur.isSuccess()) { l.fail++; System.debug('FAIL ' + key + ' then#' + n + ': ' + l.errs(ur.getErrors())); break; }
            }
        }
    } catch (Exception e) {
        l.fail++;
        System.debug('FAIL ' + key + ' (' + obj + '): EXCEPTION ' + e.getMessage());
    }
}

for (Object c : (List<Object>) pl.get('cleanup')) {
    String q = l.subst((String) c);
    try {
        List<SObject> d = Database.query(q);
        Integer del = 0;
        for (Database.DeleteResult dr : Database.delete(d, false)) if (dr.isSuccess()) del++;
        System.debug('INFO_CLEANUP:' + del + '/' + d.size() + ' <= ' + q);
    } catch (Exception e) { System.debug('FAIL cleanup: ' + e.getMessage() + ' <= ' + q); }
}
System.debug('SUMMARY batch: ok=' + l.ok + ' fail=' + l.fail);
