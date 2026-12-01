// utils.js
// Enthält allgemeine Hilfsfunktionen, die in beiden Seiten verwendet werden.

window.App = window.App || {};

App.utils = {
    /**
     * Gibt die aktuelle Uhrzeit im Format HH:MM zurück.
     * @returns {string} Aktuelle Uhrzeit (z.B. "14:30")
     */
    nowHHMM: function() {
        const d = new Date();
        return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
    },

    /**
     * Sicherer Zugriff auf encodeURIComponent (falls nötig erweiterbar).
     */
    encodeParam: function(param) {
        return encodeURIComponent(param);
    }
};