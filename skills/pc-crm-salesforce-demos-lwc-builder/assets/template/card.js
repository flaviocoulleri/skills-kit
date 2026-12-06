import { LightningElement, api } from 'lwc';
import __METHOD__ from '@salesforce/apex/__CONTROLLER__.__METHOD__';

const EMPTY_VALUE = '—';
const LOCALE = 'es-MX';

// Accepts an absolute https URL or a same-origin Salesforce Files download path;
// rejects javascript:/data: URIs.
const SAFE_URL_PATTERN = /^(https:\/\/|\/)/i;

// Badge palette. Keys are the REAL picklist API values in the org (never guessed).
const STATUS_STYLES = {
    // Active:   '--slds-c-badge-color-background:#EAF5EE;--slds-c-badge-text-color:#056764;',
    // Inactive: '--slds-c-badge-color-background:#FDE9E7;--slds-c-badge-text-color:#BA0517;'
};

export default class __CLASS__ extends LightningElement {
    @api recordId;

    _data        = null;
    _imageError  = false;
    errorMessage = null;
    isLoading    = true;

    connectedCallback() {
        this.loadData();
    }

    async loadData() {
        try {
            this.isLoading    = true;
            this._imageError  = false;
            this._data        = await __METHOD__({ __ID_PARAM__: this.recordId });
            this.errorMessage = null;
        } catch (error) {
            this.errorMessage = (error && error.body && error.body.message)
                ? error.body.message
                : '__ERROR_MESSAGE__';
            this._data = null;
        } finally {
            this.isLoading = false;
        }
    }

    handleImageError() {
        this._imageError = true;
    }

    // ── State ────────────────────────────────────────────────────

    get showContent() {
        return !this.isLoading && !this.errorMessage && this._data !== null;
    }

    get showEmpty() {
        return !this.isLoading && !this.errorMessage && this._data === null;
    }

    // ── Header ───────────────────────────────────────────────────

    get hasImage() {
        return !this._imageError && Boolean(this.imageUrl);
    }

    get imageUrl() {
        const url = this._data ? this._data.imageUrl : null;
        return url && SAFE_URL_PATTERN.test(url) ? url : null;
    }

    get title()       { return this._data ? this._data.title       : ''; }
    get initials()    { return this._data ? this._data.initials    : ''; }
    get description() { return this._data ? this._data.description : ''; }

    get subtitle() {
        if (!this._data) return '';
        return [this._data.subtitleA, this._data.subtitleB].filter((s) => Boolean(s)).join(' · ');
    }

    // ── Badges ───────────────────────────────────────────────────

    get statusLabel() { return this._data ? (this._data.status || '') : ''; }
    get typeLabel()   { return this._data ? (this._data.type   || '') : ''; }

    get statusBadgeStyle() {
        return STATUS_STYLES[this.statusLabel] || '';
    }

    get hasBadges() {
        return Boolean(this.statusLabel || this.typeLabel);
    }

    // ── Tiles ────────────────────────────────────────────────────

    get tile1Value() { return this._data ? this._data.tile1Value : 0; }
    get tile2Value() { return this._data ? this._data.tile2Value : 0; }
    get tile3Value() { return this._data ? this._data.tile3Value : 0; }

    // ── Details ──────────────────────────────────────────────────

    get detail1Display() {
        return (this._data && this._data.detail1) || EMPTY_VALUE;
    }

    // ── Optional list ────────────────────────────────────────────

    get items()    { return this._data && this._data.items ? this._data.items : []; }
    get hasItems() { return this.items.length > 0; }

    // ── Formatters (keep only the ones the card uses) ────────────

    formatCurrency(value) {
        if (value === null || value === undefined) return EMPTY_VALUE;
        const currency = (this._data && this._data.currencyCode) || 'MXN';
        return new Intl.NumberFormat(LOCALE, {
            style: 'currency', currency, minimumFractionDigits: 0, maximumFractionDigits: 0
        }).format(value);
    }

    formatNumber(value) {
        if (value === null || value === undefined) return EMPTY_VALUE;
        return new Intl.NumberFormat(LOCALE).format(value);
    }

    formatDateTime(value) {
        if (!value) return EMPTY_VALUE;
        return new Intl.DateTimeFormat(LOCALE, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value));
    }

    formatRelativeDays(days) {
        if (days === null || days === undefined) return EMPTY_VALUE;
        if (days === 0) return 'Hoy';
        return days > 0 ? `En ${days} días` : `Hace ${Math.abs(days)} días`;
    }
}
