/**
 * Categories page logic
 */
(function () {
    if (!document.getElementById('cat-table')) return;

    async function loadCategories() {
        LoadingSpinner.show('cat-table');
        const res = await API.get('categories', { tree: true });
        DataTable.render('cat-table', {
            columns: [
                { key: 'name', label: 'Category', render: (v, row) => {
                    const indent = row.parent_id ? 'pl-6' : '';
                    return `<span class="font-medium text-slate-800 ${indent}">${row.parent_id ? '↳ ' : ''}${v}</span>`;
                }},
                { key: 'slug', label: 'Slug', render: (v) => `<span class="text-xs text-slate-400">${v || ''}</span>` },
                { key: 'description', label: 'Description', render: (v) => `<span class="text-xs text-slate-500 truncate max-w-[200px] inline-block">${v || ''}</span>` },
            ],
            data: API.items(res),
            actions: [
                { label: 'Edit', icon: 'solar:pen-2-linear', onClick: (r) => openEditCategory(r) },
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: (r) => deleteCategory(r) },
            ],
            emptyText: 'No categories. Create one!',
        });
    }

    window.openCreateCategory = function () {
        const fields = [
            { name: 'name', label: 'Category Name', required: true, placeholder: 'e.g. Plumbing Tips' },
            { name: 'description', label: 'Description', type: 'textarea', rows: 2 },
            { name: 'parent_id', label: 'Parent Category ID (optional)', placeholder: 'Leave blank for top-level' },
        ];
        Modal.show('Create Category', FormBuilder.html(fields), {
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="save-cat-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Create</button>`,
        });
        document.getElementById('save-cat-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            if (!vals.name) { Toast.error('Name required'); return; }
            const res = await API.post('categories', vals);
            if (res.ok) { Toast.success('Category created!'); Modal.hide(); loadCategories(); }
        });
    };

    window.openEditCategory = function (cat) {
        const fields = [
            { name: 'name', label: 'Category Name', required: true, value: cat.name },
            { name: 'description', label: 'Description', type: 'textarea', rows: 2, value: cat.description },
        ];
        Modal.show('Edit Category', FormBuilder.html(fields), {
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="upd-cat-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Update</button>`,
        });
        document.getElementById('upd-cat-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            const res = await API.put(`categories/${cat.id}`, vals);
            if (res.ok) { Toast.success('Updated!'); Modal.hide(); loadCategories(); }
        });
    };

    window.deleteCategory = function (cat) {
        ConfirmDialog.show(`Delete category "${cat.name}"?`, async () => {
            const res = await API.del(`categories/${cat.id}`);
            if (res.ok) { Toast.success('Deleted'); loadCategories(); }
        }, { danger: true, confirmText: 'Delete' });
    };

    window.openBulkCategories = function () {
        Modal.show('Bulk Create Categories', FormBuilder.html([
            { name: 'names', label: 'Category names (one per line)', type: 'textarea', rows: 6, placeholder: 'Plumbing\nElectrical\nAC Repair\nPainting' },
        ]), {
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="bulk-cat-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Create All</button>`,
        });
        document.getElementById('bulk-cat-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            const names = vals.names.split('\n').map(n => n.trim()).filter(Boolean);
            if (!names.length) { Toast.error('Enter at least one name'); return; }
            const res = await API.post('categories/bulk', { categories: names.map(n => ({ name: n })) });
            if (res.ok) { Toast.success(`${names.length} categories created!`); Modal.hide(); loadCategories(); }
        });
    };

    loadCategories();
})();

