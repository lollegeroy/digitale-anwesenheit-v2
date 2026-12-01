// attendance.js
(async function() {
    const urlParams = new URLSearchParams(window.location.search);
    const selectedRole = urlParams.get('role') || 'Schauspieler';
    document.getElementById('roleDisplay').textContent = selectedRole;

    let persons = [];
    let activeTimeSpan = null;
    let activeRow = null;
    let activeField = null;
    let signaturePad = null;
    let currentSignatureRow = null;

    const timeMenu = document.getElementById('timeMenu');
    const modal = document.getElementById('signatureModal');
    const canvas = document.getElementById('signatureCanvas');
    const sendButton = document.getElementById('sendButton');
    const tableWrapper = document.getElementById('tableWrapper');
    const scrollArrow = document.getElementById('scrollArrow');

    let arrowClicked = false;

    function updateScrollArrow() {
        if (!tableWrapper || !scrollArrow) return;
        if (arrowClicked) {
            scrollArrow.classList.remove('show');
            return;
        }
        const canScroll = tableWrapper.scrollWidth > tableWrapper.clientWidth;
        if (canScroll) {
            const atRight = tableWrapper.scrollLeft + tableWrapper.clientWidth >= tableWrapper.scrollWidth - 1;
            if (!atRight) scrollArrow.classList.add('show');
            else scrollArrow.classList.remove('show');
        } else {
            scrollArrow.classList.remove('show');
        }
    }

    scrollArrow.addEventListener('click', () => {
        tableWrapper.scrollTo({ left: tableWrapper.scrollWidth, behavior: 'smooth' });
        arrowClicked = true;
        scrollArrow.classList.remove('show');
    });

    tableWrapper.addEventListener('scroll', () => {
        if (!arrowClicked && scrollArrow.classList.contains('show')) {
            arrowClicked = true;
            scrollArrow.classList.remove('show');
        }
    });

    window.addEventListener('resize', updateScrollArrow);

    function renderTable() {
        const tbody = document.getElementById('tableBody');
        tbody.innerHTML = '';
        persons.forEach((p, idx) => {
            const tr = document.createElement('tr');
            tr.dataset.rowId = `r${idx}`;
            tr.dataset.role = p.role;
            tr.dataset.name = p.name;
            tr.dataset.final = 'false';
            tr.dataset.version = '0';

            const tdName = document.createElement('td');
            tdName.className = 'name-cell';
            tdName.textContent = p.name;
            tr.appendChild(tdName);

            ['checkin', 'break_start', 'break_end', 'checkout'].forEach(f => {
                const td = document.createElement('td');
                td.dataset.field = f;
                const span = document.createElement('span');
                span.className = 'time-display';
                span.textContent = '--:--';
                span.dataset.time = '';
                td.appendChild(span);
                tr.appendChild(td);
            });

            const tdSig = document.createElement('td');
            tdSig.className = 'signature-td';   // Klasse für feste Breite
            const sigSpan = document.createElement('span');
            sigSpan.className = 'signature-cell sig-incomplete';
            sigSpan.textContent = 'unvollständig';
            sigSpan.dataset.signed = 'false';
            sigSpan.dataset.signatureBase64 = '';
            tdSig.appendChild(sigSpan);
            tr.appendChild(tdSig);

            tbody.appendChild(tr);
        });
        attachTimeListeners();
        attachSignatureListeners();
        setTimeout(updateScrollArrow, 50);
    }

    async function loadServerState() {
        try {
            const serverData = await App.api.loadState(selectedRole);
            const rows = document.querySelectorAll('#tableBody tr');
            rows.forEach(row => {
                const rowName = row.dataset.name;
                const data = serverData.find(d => d.name === rowName);
                if (data) {
                    row.dataset.version = String(data.version);
                    ['checkin', 'break_start', 'break_end', 'checkout'].forEach(field => {
                        const span = row.querySelector(`td[data-field="${field}"] .time-display`);
                        if (span && data[field]) {
                            span.textContent = data[field];
                            span.dataset.time = data[field];
                            span.classList.add('filled');
                        }
                    });
                    const sigSpan = row.querySelector('.signature-cell');
                    sigSpan.dataset.signed = data.signed ? 'true' : 'false';
                    if (data.final) {
                        row.dataset.final = 'true';
                        row.classList.add('final-row');
                    }
                    updateSignatureState(row);
                }
            });
            updateScrollArrow();
        } catch (e) {
            console.error('Server-Ladefehler', e);
            App.toast.show('Fehler beim Laden der Daten', 'error');
        }
    }

    function updateSignatureState(row) {
        const checkin = row.querySelector('td[data-field="checkin"] .time-display')?.dataset.time;
        const checkout = row.querySelector('td[data-field="checkout"] .time-display')?.dataset.time;
        const sigSpan = row.querySelector('.signature-cell');
        if (!sigSpan) return;

        const bothFilled = checkin && checkout && checkin.trim() !== '' && checkout.trim() !== '';
        const isSigned = sigSpan.dataset.signed === 'true';

        if (!bothFilled) {
            sigSpan.className = 'signature-cell sig-incomplete';
            sigSpan.textContent = 'unvollständig';
            sigSpan.dataset.signed = 'false';
        } else {
            if (!isSigned) {
                sigSpan.className = 'signature-cell sig-ready';
                sigSpan.textContent = 'unterschreiben';
            } else {
                sigSpan.className = 'signature-cell sig-signed';
                sigSpan.textContent = 'erledigt';
            }
        }
    }

    function removeSignature(row, silent = false) {
        const sigSpan = row.querySelector('.signature-cell');
        if (sigSpan.dataset.signed === 'true') {
            if (!silent && !confirm('Unterschrift wirklich entfernen?')) return false;
            sigSpan.dataset.signed = 'false';
            sigSpan.dataset.signatureBase64 = '';
            updateSignatureState(row);
            markRowDirty(row);
            if (!silent) App.toast.show('Unterschrift entfernt');
            return true;
        }
        return false;
    }

    function attachTimeListeners() {
        document.querySelectorAll('.time-display').forEach(span => {
            span.addEventListener('click', (e) => {
                e.stopPropagation();
                const row = span.closest('tr');
                if (row.dataset.final === 'true') return;

                const td = span.closest('td');
                activeTimeSpan = span;
                activeRow = row;
                activeField = td.dataset.field;

                const rect = span.getBoundingClientRect();
                timeMenu.style.display = 'block';
                timeMenu.style.left = rect.left + window.scrollX + 'px';
                timeMenu.style.top = rect.bottom + window.scrollY + 2 + 'px';

                document.getElementById('autoFillTime').onclick = () => {
                    setTime(span, App.utils.nowHHMM(), row);
                    App.toast.show('Uhrzeit eingetragen');
                    hideMenu();
                };
                document.getElementById('manualTimeEntry').onclick = () => {
                    const oldVal = span.dataset.time || App.utils.nowHHMM();
                    const input = document.createElement('input');
                    input.type = 'time';
                    input.className = 'time-input-inline';
                    input.value = oldVal;
                    input.step = '60';

                    const parent = span.parentNode;
                    parent.replaceChild(input, span);
                    input.focus();
                    hideMenu();

                    const commit = () => {
                        let newTime = input.value;
                        if (newTime) {
                            const newSpan = document.createElement('span');
                            newSpan.className = 'time-display';
                            setTime(newSpan, newTime, row);
                            parent.replaceChild(newSpan, input);
                            attachTimeListeners();
                            updateSignatureState(row);
                            updateGlobalState();
                            App.toast.show('Uhrzeit eingetragen');
                        } else {
                            const oldSpan = document.createElement('span');
                            oldSpan.className = 'time-display';
                            oldSpan.textContent = span.dataset.time || '--:--';
                            oldSpan.dataset.time = span.dataset.time || '';
                            parent.replaceChild(oldSpan, input);
                            attachTimeListeners();
                            updateGlobalState();
                        }
                    };
                    input.addEventListener('blur', commit);
                    input.addEventListener('keypress', (e) => { if (e.key === 'Enter') { e.preventDefault(); commit(); } });
                };
            });
        });
    }

    function setTime(span, value, row) {
        const sigSpan = row.querySelector('.signature-cell');
        if (sigSpan.dataset.signed === 'true') {
            removeSignature(row, true);
        }
        span.textContent = value;
        span.dataset.time = value;
        span.classList.add('filled');
        updateSignatureState(row);
        markRowDirty(row);
    }

    /**
     * Skaliert das Canvas auf die tatsaechliche CSS-Groesse x devicePixelRatio.
     * Muss bei jedem Oeffnen und bei resize/orientationchange aufgerufen werden.
     */
    function resizeSignatureCanvas() {
        const ratio = Math.max(window.devicePixelRatio || 1, 1);
        const rect = canvas.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) return;
        canvas.width = Math.floor(rect.width * ratio);
        canvas.height = Math.floor(rect.height * ratio);
        const ctx = canvas.getContext('2d');
        ctx.scale(ratio, ratio);
        // Weisser Hintergrund (SignaturePad malt sonst ueber Rauschen)
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, rect.width, rect.height);
        if (signaturePad) signaturePad.clear(); // Inhalt geht beim Resize verloren
    }

    function openSignatureModal(row) {
        currentSignatureRow = row;

        // Namen im Modal-Header anzeigen
        const nameCell = row.querySelector('.name-cell');
        const nameEl = document.getElementById('sigPersonName');
        if (nameEl && nameCell) nameEl.textContent = 'Unterschrift: ' + nameCell.textContent.trim();

        // Body sperren (kein Scroll, kein Zoom, kein Seiten-Bounce)
        document.body.classList.add('sig-modal-open');
        modal.classList.add('active');

        // Canvas nach dem Layout skalieren (warten bis modal sichtbar)
        requestAnimationFrame(() => {
            resizeSignatureCanvas();
            if (!signaturePad) {
                signaturePad = new SignaturePad(canvas, {
                    backgroundColor: 'rgb(255,255,255)',
                    penColor: 'rgb(15,23,42)',
                    minWidth: 1.2,
                    maxWidth: 3.0,
                    throttle: 8,
                    minDistance: 1,
                    velocityFilterWeight: 0.55
                });
            } else {
                signaturePad.clear();
            }
        });
    }

    function closeSignatureModal() {
        modal.classList.remove('active');
        document.body.classList.remove('sig-modal-open');
    }

    function attachSignatureListeners() {
        document.querySelectorAll('.signature-cell').forEach(cell => {
            cell.addEventListener('click', (e) => {
                e.stopPropagation();
                const row = cell.closest('tr');
                if (row.dataset.final === 'true') return;

                if (cell.dataset.signed === 'true') {
                    removeSignature(row, false);
                    return;
                }

                if (cell.classList.contains('sig-incomplete')) {
                    App.toast.show('Bitte erst Eintragen und Austragen ausfüllen', 'error');
                    return;
                }

                openSignatureModal(row);
            });
        });
    }

    document.getElementById('clearSignature').addEventListener('click', () => {
        if (signaturePad) signaturePad.clear();
    });
    document.getElementById('cancelSignature').addEventListener('click', () => {
        closeSignatureModal();
    });

    // Undo-Button: letzten Strich zurueck
    const undoBtn = document.getElementById('undoSignature');
    if (undoBtn) {
        undoBtn.addEventListener('click', () => {
            if (!signaturePad) return;
            const data = signaturePad.toData();
            if (data && data.length > 0) {
                data.pop();
                signaturePad.fromData(data);
            }
        });
    }

    document.getElementById('saveSignature').addEventListener('click', () => {
        if (!signaturePad || signaturePad.isEmpty()) {
            App.toast.show('Bitte unterschreiben', 'error');
            return;
        }
        const dataURL = signaturePad.toDataURL('image/png');
        if (currentSignatureRow) {
            const sigSpan = currentSignatureRow.querySelector('.signature-cell');
            sigSpan.textContent = 'erledigt';
            sigSpan.dataset.signed = 'true';
            sigSpan.dataset.signatureBase64 = dataURL;
            updateSignatureState(currentSignatureRow);
            markRowDirty(currentSignatureRow);
            App.toast.show('Unterschrieben');
        }
        closeSignatureModal();
    });

    // Bei Rotation / Resize Canvas anpassen (waehrend Modal offen ist)
    window.addEventListener('resize', () => {
        if (modal.classList.contains('active')) resizeSignatureCanvas();
    });
    window.addEventListener('orientationchange', () => {
        if (modal.classList.contains('active')) {
            setTimeout(resizeSignatureCanvas, 200);
        }
    });

    // Mobile Scroll-/Zoom-/Pull-to-Refresh-Gesten hart unterbinden solange Modal offen
    ['touchmove', 'gesturestart', 'gesturechange', 'gestureend'].forEach(evt => {
        document.addEventListener(evt, (e) => {
            if (document.body.classList.contains('sig-modal-open')) {
                e.preventDefault();
            }
        }, { passive: false });
    });

    // Doppel-Tipp-Zoom auf iOS verhindern (nur waehrend Modal aktiv)
    let lastTouchEnd = 0;
    document.addEventListener('touchend', (e) => {
        if (!document.body.classList.contains('sig-modal-open')) return;
        const now = Date.now();
        if (now - lastTouchEnd <= 350) e.preventDefault();
        lastTouchEnd = now;
    }, { passive: false });

    function markRowDirty(row) {
        updateGlobalState();
    }

    function getRowValues(row) {
        return {
            checkin: row.querySelector('td[data-field="checkin"] .time-display')?.dataset.time || '',
            break_start: row.querySelector('td[data-field="break_start"] .time-display')?.dataset.time || '',
            break_end: row.querySelector('td[data-field="break_end"] .time-display')?.dataset.time || '',
            checkout: row.querySelector('td[data-field="checkout"] .time-display')?.dataset.time || '',
            signed: row.querySelector('.signature-cell').dataset.signed === 'true',
            signatureBase64: row.querySelector('.signature-cell').dataset.signatureBase64 || null
        };
    }

    function isRowDirty(row) {
        if (row.dataset.final === 'true') return false;
        const initial = {
            checkin: row.dataset.initial_checkin || '',
            break_start: row.dataset.initial_break_start || '',
            break_end: row.dataset.initial_break_end || '',
            checkout: row.dataset.initial_checkout || '',
            signed: row.dataset.initial_signed === 'true'
        };
        const current = getRowValues(row);
        return (current.checkin !== initial.checkin ||
                current.break_start !== initial.break_start ||
                current.break_end !== initial.break_end ||
                current.checkout !== initial.checkout ||
                current.signed !== initial.signed);
    }

    function anyDirty() {
        const rows = document.querySelectorAll('#tableBody tr');
        for (let row of rows) {
            if (isRowDirty(row)) return true;
        }
        return false;
    }

    function anySignedNotFinal() {
        const rows = document.querySelectorAll('#tableBody tr');
        for (let row of rows) {
            if (row.dataset.final !== 'true') {
                const signed = row.querySelector('.signature-cell').dataset.signed === 'true';
                if (signed) return true;
            }
        }
        return false;
    }

    function updateGlobalState() {
        const dirty = anyDirty();
        if (dirty) {
            sendButton.classList.add('show');
            if (anySignedNotFinal()) {
                sendButton.textContent = 'Einreichen (final)';
            } else {
                sendButton.textContent = 'Änderungen senden';
            }
        } else {
            sendButton.classList.remove('show');
        }
    }

    function saveRowAsInitial(row) {
        row.dataset.initial_checkin = row.querySelector('td[data-field="checkin"] .time-display')?.dataset.time || '';
        row.dataset.initial_break_start = row.querySelector('td[data-field="break_start"] .time-display')?.dataset.time || '';
        row.dataset.initial_break_end = row.querySelector('td[data-field="break_end"] .time-display')?.dataset.time || '';
        row.dataset.initial_checkout = row.querySelector('td[data-field="checkout"] .time-display')?.dataset.time || '';
        const signed = row.querySelector('.signature-cell').dataset.signed === 'true';
        row.dataset.initial_signed = signed ? 'true' : 'false';
    }

    function setInitialValues() {
        const rows = document.querySelectorAll('#tableBody tr');
        rows.forEach(row => saveRowAsInitial(row));
    }

    sendButton.addEventListener('click', async () => {
        const rows = document.querySelectorAll('#tableBody tr');
        const submissions = [];

        rows.forEach(row => {
            if (isRowDirty(row)) {
                const values = getRowValues(row);
                submissions.push({
                    name: row.dataset.name,
                    role: row.dataset.role,
                    version: row.dataset.version,
                    checkin: values.checkin,
                    break_start: values.break_start,
                    break_end: values.break_end,
                    checkout: values.checkout,
                    signed: values.signed,
                    final: values.signed,
                    signatureBase64: values.signatureBase64
                });
            }
        });

        if (submissions.length === 0) {
            App.toast.show('Keine Änderungen zu senden', 'error');
            return;
        }

        try {
            await App.api.submitChanges(submissions);

            submissions.forEach(sub => {
                const row = Array.from(rows).find(r => r.dataset.name === sub.name);
                if (row) {
                    { const parts = row.dataset.version.split(':'); row.dataset.version = parts[0] + ':' + (Number(parts[1]) + 1); }
                    if (sub.final) {
                        row.dataset.final = 'true';
                        row.classList.add('final-row');
                    }
                    saveRowAsInitial(row);
                }
            });
            updateGlobalState();

            const finalCount = submissions.filter(s => s.final).length;
            if (finalCount > 0 && finalCount === submissions.length) {
                App.toast.show('Final eingereicht');
            } else {
                App.toast.show('Gesendet');
            }
        } catch (e) {
            App.toast.show('Fehler beim Senden: ' + e.message, 'error');
        }
    });

    function hideMenu() { timeMenu.style.display = 'none'; }
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.time-menu')) hideMenu();
    });

    // ==============================
    // Auto-Refresh (pausiert bei Bearbeitung)
    // ==============================
    const AUTO_REFRESH_INTERVAL = 10000; // 10 Sekunden
    let autoRefreshTimer = null;

    function isUserEditing() {
        // 1. Ungesendete Änderungen vorhanden
        if (anyDirty()) return true;
        // 2. Zeitmenü ist offen
        if (timeMenu.style.display === 'block') return true;
        // 3. Signatur-Modal ist offen
        if (modal.classList.contains('active')) return true;
        // 4. Ein manuelles Zeit-Input-Feld ist aktiv
        if (document.querySelector('.time-input-inline')) return true;
        return false;
    }

    async function autoRefresh() {
        if (isUserEditing()) return; // Überspringe Refresh wenn Benutzer bearbeitet

        try {
            const serverData = await App.api.loadState(selectedRole);
            const rows = document.querySelectorAll('#tableBody tr');

            rows.forEach(row => {
                // Nur nicht-dirty Zeilen aktualisieren (Zeilen die der Benutzer nicht verändert hat)
                if (isRowDirty(row)) return;

                const rowName = row.dataset.name;
                const data = serverData.find(d => d.name === rowName);
                if (!data) return;
                row.dataset.version = String(data.version);

                // Zeitfelder aktualisieren
                ['checkin', 'break_start', 'break_end', 'checkout'].forEach(field => {
                    const span = row.querySelector(`td[data-field="${field}"] .time-display`);
                    if (!span) return;
                    const serverVal = data[field] || '';
                    if (span.dataset.time !== serverVal) {
                        span.dataset.time = serverVal;
                        span.textContent = serverVal || '--:--';
                        if (serverVal) span.classList.add('filled');
                        else span.classList.remove('filled');
                    }
                });

                // Signatur- und Final-Status aktualisieren
                const sigSpan = row.querySelector('.signature-cell');
                sigSpan.dataset.signed = data.signed ? 'true' : 'false';
                if (data.final && row.dataset.final !== 'true') {
                    row.dataset.final = 'true';
                    row.classList.add('final-row');
                }
                updateSignatureState(row);
                saveRowAsInitial(row);
            });
        } catch (e) {
            // Stille Fehlerbehandlung bei Auto-Refresh (kein Toast um nicht zu stören)
            console.warn('Auto-Refresh fehlgeschlagen:', e.message);
        }
    }

    function startAutoRefresh() {
        if (autoRefreshTimer) return;
        autoRefreshTimer = setInterval(autoRefresh, AUTO_REFRESH_INTERVAL);
    }

    function stopAutoRefresh() {
        if (autoRefreshTimer) {
            clearInterval(autoRefreshTimer);
            autoRefreshTimer = null;
        }
    }

    // Auto-Refresh pausieren wenn Tab nicht sichtbar
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            stopAutoRefresh();
        } else {
            startAutoRefresh();
        }
    });

    async function init() {
        try {
            persons = await App.api.loadPersons(selectedRole);
            renderTable();
            await loadServerState();
            setInitialValues();
            updateGlobalState();
            startAutoRefresh();
        } catch (e) {
            console.error('Initialisierungsfehler', e);
            App.toast.show('Fehler beim Laden der Personen', 'error');
        }
    }

    init();
})();