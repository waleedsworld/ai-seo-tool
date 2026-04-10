/**
 * Locations page logic — list, create, edit (PUT), kind-aware form hints.
 */
(function () {
    if (!document.getElementById('loc-table')) return;

    let allLocs = [];
    const emirates = ['Abu Dhabi', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah', 'Fujairah'];

    const KIND_OPTIONS = [
        { value: 'general', label: 'General (show all fields)' },
        { value: 'emirate_entry', label: 'Whole emirate (e.g. Dubai-wide)' },
        { value: 'city_entry', label: 'City / municipality' },
        { value: 'area_entry', label: 'Neighborhood or area inside a city' },
        { value: 'landmark', label: 'Landmark or named place' },
    ];

    function locationKindBlockHtml(selectedKind) {
        const opts = KIND_OPTIONS.map((o) => {
            const sel = o.value === selectedKind ? ' selected' : '';
            return `<option value="${o.value}"${sel}>${o.label}</option>`;
        }).join('');
        return `<div class="space-y-1 mb-4 rounded-lg border border-slate-100 bg-slate-50/80 p-3">
            <label class="block text-xs font-medium text-slate-700" for="loc-field-kind">What kind of location is this?</label>
            <select id="loc-field-kind" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white">${opts}</select>
            <p id="loc-kind-help" class="text-[11px] text-slate-600 leading-snug mt-1"></p>
        </div>`;
    }

    function inferInitialKind(loc) {
        if (!loc || !loc.name) return 'general';
        const nm = (loc.name || '').trim().toLowerCase();
        const em = (loc.emirate || '').trim().toLowerCase();
        const ct = (loc.city || '').trim().toLowerCase();
        const ar = (loc.area || '').trim();
        if (ar) return 'area_entry';
        if (em && nm === em && !ct) return 'emirate_entry';
        if (ct && nm === ct) return 'city_entry';
        return 'general';
    }

    function syncLocationKindUi(body) {
        if (!body) return;
        const kindEl = body.querySelector('#loc-field-kind');
        const help = body.querySelector('#loc-kind-help');
        const cityInput = body.querySelector('[name="city"]');
        const cityWrap = cityInput ? cityInput.closest('div') : null;
        const kind = kindEl ? kindEl.value : 'general';

        const messages = {
            general: 'Use Emirate and City as needed. Area is optional for sub-city places.',
            emirate_entry: 'Emirate-wide coverage. The City field is hidden — use Name + Emirate only unless you need a finer city label.',
            city_entry: 'A municipality: set City (often matches Location name) and Emirate. Add Area only for inner neighborhoods.',
            area_entry: 'A neighborhood: set Location name to the area, City to the parent municipality, and Emirate.',
            landmark: 'A specific place: fill Name, Emirate, and City for geographic context; use Landmarks for nearby references.',
        };
        if (help) help.textContent = messages[kind] || messages.general;

        if (cityWrap) {
            if (kind === 'emirate_entry') {
                cityWrap.classList.add('hidden');
                if (cityInput) cityInput.value = '';
            } else {
                cityWrap.classList.remove('hidden');
            }
        }
    }

    function bindLocationKindListeners(body) {
        const kindEl = body.querySelector('#loc-field-kind');
        if (!kindEl || kindEl.dataset.bound) return;
        kindEl.dataset.bound = '1';
        kindEl.addEventListener('change', () => syncLocationKindUi(body));
        syncLocationKindUi(body);
    }

    function locationFormFields(loc) {
        const l = loc || {};
        const emOpts = [{ value: '', label: '-- Select --' }, ...emirates];
        return [
            { name: 'name', label: 'Location name', required: true, value: l.name, placeholder: 'e.g. Dubai Marina or Dubai' },
            { name: 'emirate', label: 'Emirate', type: 'select', value: l.emirate, options: emOpts },
            { name: 'city', label: 'City / municipality', value: l.city, placeholder: 'e.g. Dubai (parent city for an area)' },
            { name: 'area', label: 'Area / neighborhood (optional)', value: l.area, placeholder: 'e.g. Marina Walk' },
            { name: 'district', label: 'District (optional)', value: l.district, placeholder: 'Administrative district if relevant' },
            { name: 'landmarks', label: 'Landmarks (optional)', value: l.landmarks, type: 'textarea', rows: 2, placeholder: 'Notable nearby places for local SEO' },
            { name: 'description', label: 'Description (optional)', value: l.description, type: 'textarea', rows: 2 },
            { name: 'lat', label: 'Latitude (optional)', value: l.lat, placeholder: '25.0772' },
            { name: 'lng', label: 'Longitude (optional)', value: l.lng, placeholder: '55.1398' },
        ];
    }

    async function init() {
        const sel = document.getElementById('filter-emirate');
        emirates.forEach((e) => {
            const o = document.createElement('option');
            o.value = e;
            o.textContent = e;
            sel.appendChild(o);
        });

        await loadLocations();
        await loadEmirates();
    }

    async function loadLocations() {
        LoadingSpinner.show('loc-table');
        const emirate = document.getElementById('filter-emirate')?.value;
        const search = document.getElementById('loc-search')?.value;
        const res = await API.get('locations', { emirate, search });
        allLocs = API.items(res);
        DataTable.render('loc-table', {
            columns: [
                { key: 'name', label: 'Location', render: (v) => `<span class="font-medium text-slate-800">${v}</span>` },
                { key: 'emirate', label: 'Emirate' },
                { key: 'city', label: 'City' },
                { key: 'area', label: 'Area', render: (v) => v ? `<span class="text-xs text-slate-600">${v}</span>` : '—' },
            ],
            data: allLocs,
            actions: [
                { label: 'Edit', icon: 'solar:pen-2-linear', onClick: (r) => openEditLocation(r) },
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: async (r) => {
                    ConfirmDialog.show(`Delete location "${r.name}"?`, async () => {
                        await API.del(`locations/${r.id}`);
                        loadLocations();
                    }, { danger: true, confirmText: 'Delete' });
                }},
            ],
            emptyText: 'No locations. Seed UAE locations to get started!',
        });
    }

    async function loadEmirates() {
        const res = await API.get('locations/emirates', null, { silent: true });
        const data = res.data || {};
        const overview = document.getElementById('emirates-overview');
        if (!overview) return;
        const emirateList = data.emirates || emirates;
        overview.innerHTML = emirateList.map((e) => `
            <div class="bg-white border border-slate-200 rounded-xl p-3 text-center shadow-subtle cursor-pointer hover:border-brand-300 transition-colors" onclick="document.getElementById('filter-emirate').value='${e}';loadLocations();">
                <iconify-icon icon="solar:map-point-linear" class="text-brand-600 mb-1" width="20"></iconify-icon>
                <div class="text-xs font-medium text-slate-800">${e}</div>
            </div>`).join('');
    }

    window.seedUAE = async function () {
        Toast.info('Seeding UAE locations...');
        const res = await API.post('locations/seed-uae');
        if (res.ok) { Toast.success('UAE locations seeded!'); loadLocations(); }
    };

    function openLocationModal(loc, isEdit) {
        const initialKind = isEdit ? inferInitialKind(loc) : 'general';
        const title = isEdit ? 'Edit Location' : 'Add Location';
        const btnId = isEdit ? 'save-loc-edit-btn' : 'save-loc-btn';
        const btnLabel = isEdit ? 'Save changes' : 'Create';

        Modal.show(title, locationKindBlockHtml(initialKind) + FormBuilder.html(locationFormFields(loc)), {
            width: 'max-w-lg',
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="${btnId}" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">${btnLabel}</button>`,
        });

        const body = Modal.getBody();
        bindLocationKindListeners(body);

        document.getElementById(btnId).addEventListener('click', async () => {
            const vals = FormBuilder.getValues(body);
            const kind = body.querySelector('#loc-field-kind')?.value || 'general';
            if (kind === 'emirate_entry') vals.city = '';

            if (!vals.name) { Toast.error('Location name is required'); return; }
            if (!vals.emirate) { Toast.error('Select an emirate'); return; }

            if (isEdit) {
                const res = await API.put(`locations/${loc.id}`, vals);
                if (res.ok) { Toast.success('Location updated'); Modal.hide(); loadLocations(); }
                else if (res.data?.error) Toast.error(res.data.error);
            } else {
                const res = await API.post('locations', vals);
                if (res.ok) { Toast.success('Location created!'); Modal.hide(); loadLocations(); }
                else if (res.data?.error) Toast.error(res.data.error);
            }
        });
    }

    window.openCreateLocation = function () {
        openLocationModal(null, false);
    };

    window.openEditLocation = function (loc) {
        if (!loc || !loc.id) return;
        openLocationModal(loc, true);
    };

    window.loadLocations = loadLocations;
    document.getElementById('filter-emirate')?.addEventListener('change', loadLocations);
    document.getElementById('loc-search')?.addEventListener('input', loadLocations);

    init();
})();
