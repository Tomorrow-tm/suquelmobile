(() => {
    const formatEuro = (amount) => amount.toLocaleString('it-IT', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

    const cards = [...document.querySelectorAll('.product-card-wrap')];
    const search = document.querySelector('#catalog-search');
    const kind = document.querySelector('#catalog-kind');
    const filters = [...document.querySelectorAll('.catalog-filter')];
    const count = document.querySelector('#catalog-count');
    const empty = document.querySelector('#catalog-empty');

    function filterCatalog() {
        if (!cards.length) return;
        const selectedCategories = filters.filter((item) => item.checked).map((item) => item.value);
        const term = (search?.value || '').trim().toLocaleLowerCase('it');
        let visible = 0;
        cards.forEach((card) => {
            const matchesCategory = !selectedCategories.length || selectedCategories.includes(card.dataset.category);
            const matchesKind = !kind?.value || kind.value === card.dataset.kind;
            const matchesSearch = !term || card.dataset.search.includes(term);
            const show = matchesCategory && matchesKind && matchesSearch;
            card.classList.toggle('d-none', !show);
            if (show) visible += 1;
        });
        if (count) count.textContent = visible;
        empty?.classList.toggle('d-none', visible !== 0);
    }
    filters.forEach((item) => item.addEventListener('change', filterCatalog));
    kind?.addEventListener('change', filterCatalog);
    search?.addEventListener('input', filterCatalog);
    document.querySelector('#filter-reset')?.addEventListener('click', () => {
        filters.forEach((item) => { item.checked = false; });
        if (kind) kind.value = '';
        if (search) search.value = '';
        filterCatalog();
    });

    const cartItems = [...document.querySelectorAll('.cart-item')];
    function updateCart() {
        let subtotal = 0;
        let pieces = 0;
        document.querySelectorAll('.cart-item').forEach((item) => {
            const quantityInput = item.querySelector('.cart-quantity');
            const quantity = Math.max(1, Number.parseInt(quantityInput.value || '1', 10));
            quantityInput.value = quantity;
            const line = Number(item.dataset.unitPrice) * quantity;
            subtotal += line;
            pieces += quantity;
            item.querySelector('.line-total').textContent = formatEuro(line);
        });
        const subtotalText = formatEuro(subtotal);
        const subtotalNode = document.querySelector('#cart-subtotal');
        const totalNode = document.querySelector('#cart-total');
        const piecesNode = document.querySelector('#cart-quantity-total');
        if (subtotalNode) subtotalNode.textContent = subtotalText;
        if (totalNode) totalNode.textContent = subtotalText;
        if (piecesNode) piecesNode.textContent = `${pieces} ${pieces === 1 ? 'pezzo' : 'pezzi'}`;
        document.querySelector('#cart-empty')?.classList.toggle('d-none', document.querySelectorAll('.cart-item').length !== 0);
        document.querySelector('.cart-table-heading')?.classList.toggle('d-none', document.querySelectorAll('.cart-item').length === 0);
    }
    cartItems.forEach((item) => {
        item.querySelector('.cart-quantity')?.addEventListener('change', updateCart);
        item.querySelectorAll('.quantity-change').forEach((button) => button.addEventListener('click', () => {
            const input = item.querySelector('.cart-quantity');
            input.value = Math.max(1, Number.parseInt(input.value || '1', 10) + Number(button.dataset.change));
            updateCart();
        }));
        item.querySelector('.remove-item')?.addEventListener('click', () => { item.remove(); updateCart(); });
    });

    document.querySelectorAll('.demo-add-form').forEach((form) => form.addEventListener('submit', (event) => {
        event.preventDefault();
        const data = new FormData(form);
        const table = document.querySelector(`#${form.dataset.list}-table`);
        if (!table) return;
        const nextId = 21 + table.rows.length;
        const row = table.insertRow();
        row.insertCell().className = 'table-code';
        row.cells[0].textContent = `D-${String(nextId).padStart(3, '0')}`;
        const person = row.insertCell();
        const name = document.createElement('strong');
        name.textContent = `${data.get('first_name')} ${data.get('last_name')}`;
        const email = document.createElement('small');
        email.className = 'table-subline';
        email.textContent = data.get('email');
        person.append(name, email);
        row.insertCell().textContent = data.get('role');
        const status = row.insertCell();
        status.innerHTML = '<span class="status-pill status-green"><span></span>Attivo</span>';
        const total = document.querySelector('#employees-count');
        if (total) total.textContent = table.rows.length;
        const footerTotal = document.querySelector('#employees-foot-count');
        if (footerTotal) footerTotal.textContent = table.rows.length;
        form.reset();
        form.closest('details').open = false;
    }));

    const customerTable = document.querySelector('#customers-table');
    const customerForm = document.querySelector('#customer-form');
    const customerPanel = document.querySelector('#customer-panel');
    const customerSearch = document.querySelector('#customer-search');
    const customerCount = document.querySelector('#customers-count');

    function setCustomerCell(row, index, value, className = '') {
        const cell = row.cells[index];
        cell.replaceChildren();
        const span = document.createElement('span');
        if (className) span.className = className;
        span.textContent = value;
        cell.append(span);
    }
    customerTable?.addEventListener('click', (event) => {
        const button = event.target.closest('[data-customer-edit]');
        if (!button) return;
        const row = button.closest('tr');
        customerForm.elements.code.value = row.dataset.code;
        customerForm.elements.name.value = row.dataset.name;
        customerForm.elements.kind.value = row.dataset.kind;
        customerForm.elements.tax.value = row.dataset.tax;
        customerForm.elements.email.value = row.dataset.email;
        customerForm.elements.phone.value = row.dataset.phone;
        document.querySelector('#customer-form-title').textContent = 'Modifica cliente';
        customerPanel.open = true;
        customerForm.elements.name.focus();
    });
    customerForm?.addEventListener('submit', (event) => {
        event.preventDefault();
        const data = new FormData(customerForm);
        const currentCode = data.get('code');
        let row = currentCode ? customerTable.querySelector(`[data-code="${CSS.escape(currentCode)}"]`) : null;
        const isNew = !row;
        if (isNew) {
            const nextId = 1049 + Math.max(0, customerTable.rows.length - 4);
            row = customerTable.insertRow();
            row.insertCell().className = 'table-code';
            row.insertCell();
            row.insertCell();
            row.insertCell();
            row.insertCell().className = 'text-end';
            row.cells[4].innerHTML = '<button class="btn btn-sm btn-outline-secondary" type="button" data-customer-edit>Modifica</button>';
            row.dataset.code = `C-${nextId}`;
        }
        row.dataset.name = data.get('name');
        row.dataset.kind = data.get('kind');
        row.dataset.tax = data.get('tax');
        row.dataset.email = data.get('email');
        row.dataset.phone = data.get('phone');
        row.cells[0].textContent = row.dataset.code;
        setCustomerCell(row, 1, data.get('name'));
        setCustomerCell(row, 2, data.get('kind'), 'type-pill');
        row.cells[3].replaceChildren();
        const email = document.createElement('span');
        email.textContent = data.get('email');
        const phone = document.createElement('small');
        phone.className = 'table-subline';
        phone.textContent = data.get('phone');
        row.cells[3].append(email, phone);
        if (customerCount) customerCount.textContent = customerTable.rows.length;
        customerForm.reset();
        customerForm.elements.code.value = '';
        document.querySelector('#customer-form-title').textContent = 'Nuovo cliente';
        customerPanel.open = false;
        customerSearch?.dispatchEvent(new Event('input'));
    });
    customerSearch?.addEventListener('input', () => {
        const term = customerSearch.value.trim().toLocaleLowerCase('it');
        customerTable?.querySelectorAll('tr').forEach((row) => {
            row.classList.toggle('d-none', !row.textContent.toLocaleLowerCase('it').includes(term));
        });
    });
    document.querySelector('#customer-kind')?.addEventListener('change', (event) => {
        const label = document.querySelector('#customer-tax-label');
        if (label) label.textContent = event.target.value === 'Azienda' ? 'Partita IVA' : 'Codice fiscale';
    });

    document.querySelector('#order-status-filter')?.addEventListener('change', (event) => {
        document.querySelectorAll('#orders-table tr').forEach((row) => {
            row.classList.toggle('d-none', Boolean(event.target.value) && row.dataset.status !== event.target.value);
        });
    });
    document.querySelector('#orders-table')?.addEventListener('click', (event) => {
        const button = event.target.closest('[data-cancel-draft]');
        if (!button) return;
        const row = button.closest('tr');
        row.dataset.status = 'Annullato';
        const badge = row.querySelector('.order-status');
        badge.className = 'badge rounded-pill text-bg-secondary order-status';
        badge.textContent = 'Annullato';
        button.replaceWith(document.createTextNode('—'));
        const filter = document.querySelector('#order-status-filter');
        if (filter?.value && filter.value !== 'Annullato') row.classList.add('d-none');
    });

    const addressFields = document.querySelector('#address-fields');
    document.querySelectorAll('input[name="delivery"]').forEach((choice) => choice.addEventListener('change', () => {
        document.querySelectorAll('.choice-card').forEach((card) => card.classList.toggle('selected', card.querySelector('input').checked));
        addressFields?.classList.toggle('d-none', choice.value !== 'home' || !choice.checked);
        addressFields?.querySelectorAll('input').forEach((field) => { field.required = choice.value === 'home' && choice.checked; });
    }));

    const paymentAmount = document.querySelector('#payment-amount');
    const paymentResidual = document.querySelector('#payment-residual');
    function updateResidual() {
        if (!paymentAmount || !paymentResidual) return;
        paymentResidual.textContent = `€ ${formatEuro(Math.max(0, 3530 - Number(paymentAmount.value || 0)))}`;
    }
    paymentAmount?.addEventListener('input', updateResidual);
    document.querySelector('#checkout-form')?.addEventListener('submit', (event) => {
        event.preventDefault();
        const toast = document.querySelector('#demo-toast');
        if (!toast) return;
        toast.classList.add('show');
        window.setTimeout(() => toast.classList.remove('show'), 3500);
    });
    document.querySelector('[data-toast-dismiss]')?.addEventListener('click', () => document.querySelector('#demo-toast')?.classList.remove('show'));
})();
