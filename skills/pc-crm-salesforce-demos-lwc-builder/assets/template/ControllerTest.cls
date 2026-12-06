/**
 * @description Test coverage for __CONTROLLER__.
 * @version 1.0.0
 * @license Proprietary – ProContacto
 * @author ProContacto
 */
@IsTest
private class __CONTROLLER__Test {

    @TestSetup
    static void setup() {
        // Build the minimum graph the card reads: the host record + children
        // for every tile count. Use real-looking data ("Aceros del Plata SA").
    }

    @IsTest
    static void testGetData_positive() {
        __OBJECT__ rec = [SELECT Id FROM __OBJECT__ LIMIT 1];

        Test.startTest();
        __CONTROLLER__.__DTO__ dto = __CONTROLLER__.__METHOD__(rec.Id);
        Test.stopTest();

        Assert.isNotNull(dto, 'The card should return data for an existing record.');
        Assert.areEqual(rec.Id, dto.recordId, 'Returned recordId should be the host record.');
        Assert.isNull(dto.imageUrl, 'Without an image file the avatar URL should be null.');
    }

    @IsTest
    static void testGetData_positive_imageFile() {
        __OBJECT__ rec = [SELECT Id FROM __OBJECT__ LIMIT 1];
        insert new ContentVersion(
            Title = '__IMAGE_FILE__',
            PathOnClient = '__IMAGE_FILE__.jpg',
            VersionData = Blob.valueOf('fake image bytes'),
            FirstPublishLocationId = rec.Id
        );

        Test.startTest();
        __CONTROLLER__.__DTO__ dto = __CONTROLLER__.__METHOD__(rec.Id);
        Test.stopTest();

        Assert.isTrue(
            dto.imageUrl.startsWith('/sfc/servlet.shepherd/version/download/'),
            'A __IMAGE_FILE__.jpg file on the record should populate imageUrl.'
        );
    }

    @IsTest
    static void testGetData_negative_nullId() {
        Boolean threw = false;
        try {
            __CONTROLLER__.__METHOD__(null);
        } catch (AuraHandledException e) {
            threw = true;
        }
        Assert.isTrue(threw, 'A null Id should throw an AuraHandledException.');
    }

    @IsTest
    static void testGetData_negative_wrongObjectId() {
        Boolean threw = false;
        try {
            __CONTROLLER__.__METHOD__(UserInfo.getUserId());
        } catch (Exception e) {
            threw = true;
        }
        Assert.isTrue(threw, 'An Id of another object should throw.');
    }

    @IsTest
    static void testBuildInitials() {
        Assert.areEqual('AS', __CONTROLLER__.buildInitials('Aceros del Plata SA'), 'First + last word initials.');
        Assert.areEqual('T', __CONTROLLER__.buildInitials('Telecom'), 'Single word gives one initial.');
        Assert.areEqual('?', __CONTROLLER__.buildInitials(''), 'Blank name gives a placeholder.');
    }
}
