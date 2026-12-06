// Teardown for pc-crm-salesforce-demo-automotive-builder: deletes a scenario's records and
// restores records it modified. demo.py fills the PAYLOAD token.
// Payload: { ids: [id...] (delete order, children first), prep: {sobject: {field: value}}, restore: [{sobject, id, fields}] }
String P = '/*PAYLOAD*/';
Map<String, Object> pl = (Map<String, Object>) JSON.deserializeUntyped(P);
Map<String, Schema.SObjectType> gd = Schema.getGlobalDescribe();
Map<String, Object> prep = (Map<String, Object>) pl.get('prep');
Integer ok = 0, gone = 0, fail = 0;

for (Object o : (List<Object>) pl.get('restore')) {
    Map<String, Object> r = (Map<String, Object>) o;
    SObject so = gd.get((String) r.get('sobject')).newSObject((Id) (String) r.get('id'));
    Map<String, Object> f = (Map<String, Object>) r.get('fields');
    for (String k : f.keySet()) so.put(k, f.get(k));
    Database.SaveResult sr = Database.update(so, false);
    System.debug(sr.isSuccess() ? 'RESULT_RESTORED:' + r.get('id') : 'FAIL restore ' + r.get('id') + ': ' + sr.getErrors()[0].getMessage());
}

// Primera pasada: preparar (p. ej. Order -> Draft) antes de borrar hijos como OrderItem.
List<SObject> preps = new List<SObject>();
for (Object o : (List<Object>) pl.get('ids')) {
    Id i = (Id) (String) o;
    String obj = i.getSObjectType().getDescribe().getName();
    if (prep.containsKey(obj)) {
        SObject so = gd.get(obj).newSObject(i);
        Map<String, Object> f = (Map<String, Object>) prep.get(obj);
        for (String k : f.keySet()) so.put(k, f.get(k));
        preps.add(so);
    }
}
if (!preps.isEmpty()) Database.update(preps, false);

// Segunda pasada: borrar en bloques de ids consecutivos del mismo objeto (mucho mas rapido que
// de a uno; el orden hijos-primero se mantiene porque los bloques respetan la secuencia).
List<Id> block = new List<Id>();
String blockObj = null;
List<Object> all = (List<Object>) pl.get('ids');
for (Integer n = 0; n <= all.size(); n++) {
    Id i = null;
    String obj = null;
    if (n < all.size()) {
        i = (Id) (String) all[n];
        obj = i.getSObjectType().getDescribe().getName();
        if (obj == 'ContentVersion') {          // un archivo se borra por su ContentDocument
            List<ContentVersion> cv = [SELECT ContentDocumentId FROM ContentVersion WHERE Id = :i];
            if (cv.isEmpty()) { gone++; continue; }
            i = cv[0].ContentDocumentId;
            obj = 'ContentDocument';
        }
    }
    if (blockObj != null && (obj != blockObj || n == all.size())) {
        Integer k = 0;
        for (Database.DeleteResult dr : Database.delete(block, false)) {
            if (dr.isSuccess()) ok++;
            else {
                String code = String.valueOf(dr.getErrors()[0].getStatusCode());
                if (code == 'ENTITY_IS_DELETED' || code == 'INVALID_CROSS_REFERENCE_KEY') gone++;
                else { fail++; System.debug('FAIL delete ' + blockObj + ' ' + block[k] + ': ' + code + ' ' + dr.getErrors()[0].getMessage()); }
            }
            k++;
        }
        block = new List<Id>();
    }
    if (i != null) { block.add(i); blockObj = obj; }
}
System.debug('SUMMARY teardown: deleted=' + ok + ' already_gone=' + gone + ' fail=' + fail);
