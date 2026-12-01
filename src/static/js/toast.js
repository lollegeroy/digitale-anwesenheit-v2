// toast.js
// Stellt eine einheitliche Toast-Funktion bereit.
// Das Toast-Element wird bei Bedarf dynamisch erstellt, falls es nicht im DOM existiert.

window.App = window.App || {};

App.toast = (function() {
    // Standardmäßige Dauer der Einblendung in ms
    const DEFAULT_DURATION = 2000;

    let toastElement = null;

    /**
     * Erstellt das Toast-Element, falls es nicht bereits vorhanden ist.
     * @private
     */
    function ensureToastElement() {
        if (toastElement) return;

        // Prüfen, ob bereits ein Element mit der ID 'toastMessage' existiert (z.B. aus attendance.html)
        let existing = document.getElementById('toastMessage');
        if (existing) {
            toastElement = existing;
            return;
        }

        // Sonst neues Toast-Element erstellen und zum Body hinzufügen
        toastElement = document.createElement('div');
        toastElement.id = 'toastMessage';
        toastElement.className = 'toast'; // Grundstil muss in CSS definiert sein
        document.body.appendChild(toastElement);
    }

    /**
     * Zeigt eine Toast-Nachricht an.
     * @param {string} message - Die anzuzeigende Nachricht.
     * @param {string} [type=''] - Optional: 'error' für Fehler-Toast (andere Klasse).
     * @param {number} [duration=DEFAULT_DURATION] - Anzeigedauer in ms.
     */
    function show(message, type = '', duration = DEFAULT_DURATION) {
        ensureToastElement();

        toastElement.textContent = message;
        toastElement.className = 'toast' + (type ? ' ' + type : '');
        toastElement.classList.add('show');

        setTimeout(() => {
            toastElement.classList.remove('show');
        }, duration);
    }

    return {
        show: show
    };
})();

// Für Abwärtskompatibilität kann auch die globale Funktion showToast bereitgestellt werden,
// falls alter Code diese erwartet. (Nicht zwingend erforderlich, aber praktisch.)
window.showToast = function(message, type) {
    App.toast.show(message, type);
};