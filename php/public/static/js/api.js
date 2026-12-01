// api.js
// Stellt Funktionen für API-Aufrufe (GET, POST) mit einheitlicher Fehlerbehandlung bereit.
// Setzt voraus, dass App.utils und App.toast verfügbar sind (optional für Fehlermeldungen).

window.App = window.App || {};

App.api = (function() {
    /**
     * Allgemeine fetch-Funktion mit JSON-Parsing und Fehlerbehandlung.
     * @param {string} url - Der API-Endpunkt (relativ oder absolut).
     * @param {object} [options={}] - Fetch-Optionen (method, headers, body, etc.).
     * @returns {Promise<any>} - Das geparste JSON-Objekt.
     * @throws {Error} - Bei Netzwerkfehler oder nicht-OK-Response.
     */
    async function fetchJson(url, options = {}) {
        // Standard-Headers setzen, falls nicht anders angegeben
        const headers = {
            'Accept': 'application/json',
            'X-CSRF-Token': document.querySelector('meta[name=csrf-token]').content,
            ...(options.headers || {})
        };

        const response = await fetch(url, { ...options, headers });

        if (!response.ok) {
            let errorText = `HTTP-Fehler ${response.status}`;
            try {
                const text = await response.text();
                try {
                    const errorData = JSON.parse(text);
                    errorText = errorData.message || errorText;
                } catch {
                    errorText = text || errorText;
                }
            } catch {
                // Fallback: Status-Text verwenden
            }
            throw new Error(errorText);
        }

        return await response.json();
    }

    /**
     * GET-Anfrage mit JSON-Response.
     * @param {string} url
     * @returns {Promise<any>}
     */
    function get(url) {
        return fetchJson(url, { method: 'GET' });
    }

    /**
     * POST-Anfrage mit JSON-Body und JSON-Response.
     * @param {string} url
     * @param {object} data - Das zu sendende Objekt (wird zu JSON).
     * @returns {Promise<any>}
     */
    function post(url, data) {
        return fetchJson(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
    }

    /**
     * Bequeme Funktion zum Laden von Personen (für index.js und attendance.js).
     * @param {string} [role] - Optional: Rolle, um zu filtern.
     * @returns {Promise<Array>}
     */
    function loadPersons(role) {
        let url = '/api/persons';
        if (role) {
            url += '?role=' + App.utils.encodeParam(role);
        }
        return get(url);
    }

    /**
     * Lädt den gespeicherten Zustand für eine bestimmte Rolle.
     * @param {string} role
     * @returns {Promise<Array>}
     */
    function loadState(role) {
        return get(`/api/state?role=${App.utils.encodeParam(role)}`);
    }

    /**
     * Sendet Änderungen (Submissions) an das Backend.
     * @param {Array} submissions
     * @returns {Promise<object>}
     */
    function submitChanges(submissions) {
        return post('/api/submit', { submissions });
    }

    return {
        get,
        post,
        loadPersons,
        loadState,
        submitChanges
    };
})();