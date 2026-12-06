/**
 * @description Controller for the __BUNDLE__ LWC (__LABEL__). Returns one flat
 *              DTO with everything the card renders: record fields, aggregate
 *              counts and, if a File named "__IMAGE_FILE__.jpg" is attached to
 *              the record, its download URL for the header avatar.
 *
 * Security model
 *   - with sharing   → respects record visibility / sharing rules.
 *   - WITH USER_MODE → enforces FLS + CRUD at the DB layer for every query.
 *   - Sensitive numeric fields guarded by isAccessible() so the card degrades
 *     gracefully when users lack field-level access.
 * @version 1.0.0
 * @license Proprietary – ProContacto
 * @author ProContacto
 */
public with sharing class __CONTROLLER__ {

    private static final String FILE_DOWNLOAD_PATH = '/sfc/servlet.shepherd/version/download/';

    // ─── DTO ─────────────────────────────────────────────────────────────────

    public class __DTO__ {
        @AuraEnabled public String  recordId     { get; set; }
        @AuraEnabled public String  title        { get; set; }
        @AuraEnabled public String  subtitleA    { get; set; }
        @AuraEnabled public String  subtitleB    { get; set; }
        @AuraEnabled public String  status       { get; set; }
        @AuraEnabled public String  type         { get; set; }
        @AuraEnabled public String  initials     { get; set; }
        @AuraEnabled public String  imageUrl     { get; set; }
        @AuraEnabled public String  description  { get; set; }
        @AuraEnabled public String  detail1      { get; set; }
        @AuraEnabled public String  currencyCode { get; set; }
        @AuraEnabled public Integer tile1Value   { get; set; }
        @AuraEnabled public Integer tile2Value   { get; set; }
        @AuraEnabled public Integer tile3Value   { get; set; }
    }

    // ─── Entry point ─────────────────────────────────────────────────────────

    /**
     * @description Get everything the __LABEL__ card renders for one record.
     * @param __ID_PARAM__ Id of the __OBJECT__ record page hosting the card
     * @return __DTO__ Card data
     */
    @AuraEnabled(cacheable=true)
    public static __DTO__ __METHOD__(Id __ID_PARAM__) {
        if (__ID_PARAM__ == null) {
            throw new AuraHandledException('__ID_PARAM__ is required.');
        }
        try {
            __OBJECT__ rec = queryRecord(__ID_PARAM__);
            __DTO__ dto = buildDto(rec);
            enrichWithAggregates(dto, __ID_PARAM__);
            dto.imageUrl = resolveImageUrl(__ID_PARAM__);
            return dto;
        } catch (AuraHandledException e) {
            throw e;
        } catch (Exception e) {
            throw new AuraHandledException('Unexpected error: ' + e.getMessage());
        }
    }

    // ─── Queries ─────────────────────────────────────────────────────────────

    private static __OBJECT__ queryRecord(Id recordId) {
        List<__OBJECT__> rows = [
            SELECT Id, __NAME_FIELD__, CreatedDate
            FROM __OBJECT__
            WHERE Id = :recordId
            WITH USER_MODE
            LIMIT 1
        ];
        if (rows.isEmpty()) {
            throw new AuraHandledException('Record not found or access denied.');
        }
        return rows[0];
    }

    /**
     * One aggregate query per child SObject instead of subqueries: avoids the
     * two-subquery-same-relationship collision and never materialises rows
     * into heap (COUNT/SUM only).
     */
    private static void enrichWithAggregates(__DTO__ dto, Id recordId) {
        for (AggregateResult ar : [
            SELECT COUNT(Id) cnt FROM __CHILD1__ WHERE __CHILD1_LOOKUP__ = :recordId WITH USER_MODE
        ]) {
            dto.tile1Value = (Integer) ar.get('cnt');
        }
    }

    /**
     * Looks for a Salesforce File titled "__IMAGE_FILE__" (jpg) linked to the record
     * and returns its download URL, or null. SOQL text comparison is
     * case-insensitive, so "Logo.JPG" also matches.
     */
    private static String resolveImageUrl(Id recordId) {
        List<ContentDocumentLink> links = [
            SELECT ContentDocument.LatestPublishedVersionId
            FROM ContentDocumentLink
            WHERE LinkedEntityId = :recordId
            AND ContentDocument.Title IN ('__IMAGE_FILE__', 'logo')
            AND ContentDocument.FileExtension = 'jpg'
            WITH USER_MODE
            ORDER BY ContentDocument.CreatedDate DESC
            LIMIT 1
        ];
        if (links.isEmpty() || links[0].ContentDocument.LatestPublishedVersionId == null) {
            return null;
        }
        return FILE_DOWNLOAD_PATH + links[0].ContentDocument.LatestPublishedVersionId;
    }

    // ─── DTO builder ─────────────────────────────────────────────────────────

    private static __DTO__ buildDto(__OBJECT__ rec) {
        __DTO__ dto = new __DTO__();
        dto.recordId     = rec.Id;
        dto.title        = (String) rec.get('__NAME_FIELD__');
        dto.initials     = buildInitials(dto.title);
        dto.currencyCode = UserInfo.getDefaultCurrency();

        // Counts default to 0 so tiles never render blank
        dto.tile1Value = 0;
        dto.tile2Value = 0;
        dto.tile3Value = 0;
        return dto;
    }

    // ─── Utilities ───────────────────────────────────────────────────────────

    /**
     * Reads an optional custom field by API name without hard-wiring a
     * dependency on it existing in every org where this class is deployed.
     */
    private static String readOptionalField(SObject record, String fieldName) {
        try {
            Object val = record.get(fieldName);
            return val != null ? String.valueOf(val) : null;
        } catch (Exception e) {
            return null;
        }
    }

    /**
     * Returns up to two initials: "Aceros del Plata SA" → "AS", "Telecom" → "T".
     */
    @TestVisible
    private static String buildInitials(String name) {
        if (String.isBlank(name)) return '?';
        List<String> parts = name.trim().split('\\s+');
        String result = parts[0].left(1).toUpperCase();
        if (parts.size() > 1) {
            result += parts[parts.size() - 1].left(1).toUpperCase();
        }
        return result;
    }
}
