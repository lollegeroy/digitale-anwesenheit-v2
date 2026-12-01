async function loadRoles() {
    try {
        const persons = await App.api.loadPersons(); // statt fetch
        const roles = [...new Set(persons.map(p => p.role))];
        renderRoles(roles);
    } catch (e) {
        console.error(e);
        document.getElementById('roleGrid').innerHTML = '<div class="loading" style="color:#c73e2b;">Fehler beim Laden. Bitte Seite neu laden.</div>';
        // optional Toast: App.toast.show('Fehler beim Laden', 'error');
    }
}

function renderRoles(roles) {
    const grid = document.getElementById('roleGrid');
    grid.innerHTML = '';
    if (roles.length === 0) { grid.textContent = 'Noch keine Personen vorhanden. Bitte die Verwaltung kontaktieren.'; return; }
    roles.forEach(role => {
        const link = document.createElement('a');
        link.href = `attendance.html?role=${App.utils.encodeParam(role)}`; // utils nutzen
        link.className = 'role-btn';
        link.textContent = role;
        grid.appendChild(link);
    });
}

loadRoles();