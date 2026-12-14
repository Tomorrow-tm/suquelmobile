(() => {
    const pricePlaceholder = 'XX,XX';
    const articleWithdrawnStorageKey = (slug) => `suquelmobile-demo-article-withdrawn-${slug}`;
    const isArticleWithdrawn = (slug) => sessionStorage.getItem(articleWithdrawnStorageKey(slug)) === '1';

    const cards = [...document.querySelectorAll('.product-card-wrap')];
    const search = document.querySelector('#catalog-search');
    const kind = document.querySelector('#catalog-kind');
    const filters = [...document.querySelectorAll('.catalog-filter')];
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
            const show = matchesCategory && matchesKind && matchesSearch && !isArticleWithdrawn(card.dataset.articleSlug);
            card.classList.toggle('d-none', !show);
            if (show) visible += 1;
        });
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
    filterCatalog();

    const cartItems = [...document.querySelectorAll('.cart-item')];
    function updateCart() {
        let pieces = 0;
        document.querySelectorAll('.cart-item').forEach((item) => {
            const quantityInput = item.querySelector('.cart-quantity');
            const quantity = Math.max(1, Number.parseInt(quantityInput.value || '1', 10));
            quantityInput.value = quantity;
            pieces += quantity;
            item.querySelector('.line-total').textContent = pricePlaceholder;
        });
        const subtotalNode = document.querySelector('#cart-subtotal');
        const totalNode = document.querySelector('#cart-total');
        const piecesNode = document.querySelector('#cart-quantity-total');
        if (subtotalNode) subtotalNode.textContent = pricePlaceholder;
        if (totalNode) totalNode.textContent = pricePlaceholder;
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

    function showAdminToast(message) {
        const toast = document.querySelector('#catalog-admin-toast');
        const toastMessage = document.querySelector('#catalog-admin-toast-message');
        if (!toast || !toastMessage) return;
        toastMessage.textContent = message;
        toast.classList.add('show');
        window.setTimeout(() => toast.classList.remove('show'), 3500);
    }

    const optionStorageKey = 'suquelmobile-demo-options';
    const defaultDemoOptions = [
        ...['Sabbia', 'Rovere naturale', 'Grigio perla', 'Nero opaco', 'Noce chiaro', 'Verde salvia', 'Blu notte', 'Terracotta']
            .map((value) => ({ characteristic: 'Colore', value })),
        ...['Standard', 'Premium', 'Speciale'].map((value) => ({ characteristic: 'Finitura', value })),
    ];
    const optionKey = (option) => `${option.characteristic.trim().toLocaleLowerCase('it')}::${option.value.trim().toLocaleLowerCase('it')}`;

    function readDemoOptions() {
        let savedOptions = [];
        try {
            savedOptions = JSON.parse(sessionStorage.getItem(optionStorageKey) || '[]');
        } catch {
            savedOptions = [];
        }
        const options = [...defaultDemoOptions];
        const knownOptions = new Set(options.map(optionKey));
        savedOptions.filter((option) => option?.characteristic && option?.value).forEach((option) => {
            if (knownOptions.has(optionKey(option))) return;
            options.push(option);
            knownOptions.add(optionKey(option));
        });
        return options;
    }

    document.querySelector('#option-form')?.addEventListener('submit', (event) => {
        const form = event.currentTarget;
        const data = new FormData(form);
        const option = {
            characteristic: String(data.get('characteristic') || '').trim(),
            value: String(data.get('value') || '').trim(),
        };
        const options = readDemoOptions();
        if (options.some((existing) => optionKey(existing) === optionKey(option))) {
            event.preventDefault();
            event.stopImmediatePropagation();
            showAdminToast('Questa opzione esiste già.');
            return;
        }
        options.push(option);
        sessionStorage.setItem(optionStorageKey, JSON.stringify(options));
    });

    document.querySelectorAll('.demo-admin-form').forEach((form) => form.addEventListener('submit', (event) => {
        event.preventDefault();
        if (form.hasAttribute('data-demo-article-edit')) {
            const reorderThreshold = document.querySelector('#article-reorder-threshold');
            const editedThreshold = form.elements.reorder_threshold?.value;
            if (reorderThreshold && editedThreshold !== undefined) {
                reorderThreshold.value = editedThreshold;
                sessionStorage.setItem(`suquelmobile-demo-reorder-threshold-${reorderThreshold.dataset.articleSlug}`, editedThreshold);
            }
        }
        showAdminToast(form.dataset.message);
        if (!form.hasAttribute('data-demo-article-edit')) form.reset();
        form.closest('details').open = false;
    }));

    const manufacturerForm = document.querySelector('#manufacturer-form');
    const manufacturerTable = document.querySelector('#manufacturers-table');
    manufacturerForm?.addEventListener('submit', (event) => {
        event.preventDefault();
        if (!manufacturerTable) return;
        const data = new FormData(manufacturerForm);
        const row = manufacturerTable.insertRow();
        const nameCell = row.insertCell();
        const name = document.createElement('strong');
        name.textContent = data.get('name');
        nameCell.append(name);
        row.insertCell().textContent = data.get('phone');
        row.insertCell().textContent = data.get('email');
        const total = document.querySelector('#manufacturers-count');
        if (total) total.textContent = manufacturerTable.rows.length;
        showAdminToast(manufacturerForm.dataset.message);
        manufacturerForm.reset();
        manufacturerForm.closest('details').open = false;
    });
    document.querySelector('[data-admin-toast-dismiss]')?.addEventListener('click', () => document.querySelector('#catalog-admin-toast')?.classList.remove('show'));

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
            row.dataset.code = `C-${nextId}`;
            const ordersLink = document.createElement('a');
            ordersLink.className = 'btn btn-sm btn-outline-secondary';
            ordersLink.href = `/mockups/ordini/?cliente=${encodeURIComponent(row.dataset.code)}`;
            ordersLink.textContent = 'Ordini';
            const editButton = document.createElement('button');
            editButton.className = 'btn btn-sm btn-outline-secondary ms-1';
            editButton.type = 'button';
            editButton.dataset.customerEdit = '';
            editButton.textContent = 'Modifica';
            row.cells[4].replaceChildren(ordersLink, editButton);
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

    function dateOffsetValue(days) {
        const date = new Date();
        date.setDate(date.getDate() + days);
        return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-');
    }
    function formatDemoDate(value) {
        if (!value) return '';
        const [year, month, day] = value.split('-').map(Number);
        return new Intl.DateTimeFormat('it-IT').format(new Date(year, month - 1, day));
    }
    const demoOrders = {
        'O-0001': {
            customer: 'Nome Cognome', date: 'GG/MM/AAAA', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [
                { name: 'Nome Prodotto', options: 'Verde salvia · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Sabbia · Materiale', quantity: 2, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Nero opaco', quantity: 1, unitPrice: 0 },
            ],
        },
        'O-0002': {
            customer: 'Nome Cognome', date: 'GG/MM/AAAA', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [
                { name: 'Nome Prodotto', options: 'Verde salvia · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Sabbia · Materiale', quantity: 1, unitPrice: 0 },
            ],
        },
        'O-0003': {
            customer: 'Nome Cognome', date: 'GG/MM/AAAA', status: 'Confermato', paid: 0, delivery: 'In transito', expectedDate: dateOffsetValue(7),
            items: [
                { name: 'Nome Prodotto', options: 'Sabbia · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Grigio perla · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Noce chiaro', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Rovere naturale', quantity: 1, unitPrice: 0 },
            ],
        },
        'O-0004': {
            customer: 'Nome Cognome', date: 'GG/MM/AAAA', status: 'Completato', paid: 0, delivery: 'Consegnata',
            items: [{ name: 'Nome Prodotto', options: 'Sabbia · Materiale', quantity: 1, unitPrice: 0 }],
        },
        'O-0005': {
            customer: 'Nome Cognome', date: 'GG/MM/AAAA', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [{ name: 'Nome Prodotto', options: 'Rovere naturale', quantity: 1, unitPrice: 0 }],
        },
        'O-0006': {
            customer: 'Nome Cognome', date: 'GG/MM/AAAA', status: 'Completato', paid: 0, delivery: 'Consegnata',
            items: [{ name: 'Nome Prodotto', options: 'Nero opaco', quantity: 1, unitPrice: 0 }],
        },
    };
    const statusClass = {
        Bozza: 'text-bg-secondary',
        Confermato: 'text-bg-primary',
        Completato: 'text-bg-success',
        Annullato: 'text-bg-secondary',
    };
    const statusStorageKey = (code) => `suquelmobile-demo-order-${code}`;
    const readOrderStatus = (code, fallback) => sessionStorage.getItem(statusStorageKey(code)) || fallback;
    const saveOrderStatus = (code, status) => sessionStorage.setItem(statusStorageKey(code), status);
    const expectedDeliveryDateStorageKey = (code) => `suquelmobile-demo-expected-delivery-${code}`;
    function readExpectedDeliveryDate(code, fallback) {
        const key = expectedDeliveryDateStorageKey(code);
        const savedDate = sessionStorage.getItem(key);
        if (savedDate) return savedDate;
        if (fallback) sessionStorage.setItem(key, fallback);
        return fallback || '';
    }
    const deliveryDateStorageKey = (code) => `suquelmobile-demo-effective-delivery-${code}`;
    const readActualDeliveryDate = (code, fallback) => sessionStorage.getItem(deliveryDateStorageKey(code)) || fallback || '';
    const saveActualDeliveryDate = (code, date) => sessionStorage.setItem(deliveryDateStorageKey(code), date);
    function paintOrderRow(row, status) {
        row.dataset.status = status;
        const badge = row.querySelector('.order-status');
        if (badge) {
            badge.className = `badge rounded-pill order-status ${statusClass[status] || statusClass.Bozza}`;
            badge.textContent = status;
        }
        if (status !== 'Bozza') row.querySelector('[data-cancel-draft]')?.remove();
    }
    function filterOrders(value = document.querySelector('#order-status-filter')?.value || '') {
        const customerCode = new URLSearchParams(window.location.search).get('cliente');
        let visibleCount = 0;
        document.querySelectorAll('#orders-table tr[data-order-code]').forEach((row) => {
            const matchesStatus = !value || row.dataset.status === value;
            const matchesCustomer = !customerCode || row.dataset.customerCode === customerCode;
            const visible = matchesStatus && matchesCustomer;
            row.classList.toggle('d-none', !visible);
            if (visible) visibleCount += 1;
        });
        const count = document.querySelector('#orders-count');
        if (count) count.textContent = visibleCount;
        const customerFilter = document.querySelector('#orders-customer-filter');
        if (customerFilter) {
            customerFilter.textContent = customerCode ? `Cliente ${customerCode}` : '';
            customerFilter.classList.toggle('d-none', !customerCode);
        }
        document.querySelector('#orders-filter-empty')?.classList.toggle('d-none', !customerCode || visibleCount !== 0);
    }
    document.querySelectorAll('#orders-table tr[data-order-code]').forEach((row) => {
        paintOrderRow(row, readOrderStatus(row.dataset.orderCode, row.dataset.status));
    });
    filterOrders();
    document.querySelector('#order-status-filter')?.addEventListener('change', (event) => filterOrders(event.target.value));
    document.querySelector('#orders-table')?.addEventListener('click', (event) => {
        const button = event.target.closest('[data-cancel-draft]');
        if (!button) return;
        const row = button.closest('tr');
        saveOrderStatus(row.dataset.orderCode, 'Annullato');
        paintOrderRow(row, 'Annullato');
        filterOrders();
    });
    document.querySelectorAll('[data-confirm-demo-order]').forEach((link) => link.addEventListener('click', () => {
        saveOrderStatus(link.dataset.orderCode, 'Confermato');
    }));

    const orderDetail = document.querySelector('#mockup-order-detail');
    if (orderDetail) {
        const requestedCode = orderDetail.dataset.orderCode;
        const order = demoOrders[requestedCode] || demoOrders['O-0001'];
        const orderCode = demoOrders[requestedCode] ? requestedCode : 'O-0001';
        const expectedDate = readExpectedDeliveryDate(orderCode, order.expectedDate);
        const detailItems = document.querySelector('#order-detail-items');
        const quantity = order.items.reduce((sum, item) => sum + item.quantity, 0);
        document.querySelector('#order-detail-code-top').textContent = orderCode;
        document.querySelector('#order-summary-code').textContent = orderCode;
        document.querySelector('#order-detail-customer').textContent = order.customer;
        document.querySelector('#order-detail-date').textContent = order.date;
        document.querySelector('#order-detail-quantity').textContent = `${quantity} ${quantity === 1 ? 'articolo' : 'articoli'}`;
        document.querySelector('#order-detail-paid').textContent = `€ ${pricePlaceholder}`;
        document.querySelector('#order-detail-residual').textContent = `€ ${pricePlaceholder}`;
        document.querySelector('#order-detail-delivery').textContent = order.delivery;
        document.querySelector('#order-detail-total').textContent = `€ ${pricePlaceholder}`;
        detailItems.replaceChildren();
        order.items.forEach((item) => {
            const row = document.createElement('article');
            row.className = 'cart-item order-detail-item';
            const imageLink = document.createElement('div');
            imageLink.className = 'cart-item-image photo-placeholder';
            imageLink.setAttribute('role', 'img');
            imageLink.setAttribute('aria-label', `Spazio per la foto: ${item.name}`);
            const info = document.createElement('div');
            info.className = 'cart-item-info';
            const name = document.createElement('span');
            name.className = 'cart-item-name';
            name.textContent = item.name;
            const options = document.createElement('span');
            options.textContent = item.options;
            info.append(name, options);
            const itemQuantity = document.createElement('span');
            itemQuantity.className = 'order-item-quantity';
            itemQuantity.textContent = item.quantity;
            const lineTotal = document.createElement('div');
            lineTotal.className = 'cart-line-total';
            lineTotal.textContent = `€ ${pricePlaceholder}`;
            row.append(imageLink, info, itemQuantity, lineTotal);
            detailItems.append(row);
        });

        const statusBadge = document.querySelector('#order-detail-status');
        const statusMeta = document.querySelector('#order-detail-status-meta');
        const note = document.querySelector('#order-detail-note');
        const confirmButton = document.querySelector('#order-confirm-button');
        const paymentLink = document.querySelector('#order-payment-link');
        const deliveryDateInput = document.querySelector('#order-delivery-date');
        const deliveryDateLabel = document.querySelector('#order-delivery-date-label');
        const deliveryNode = document.querySelector('#order-detail-delivery');
        const toast = document.querySelector('#order-demo-toast');
        function updateDelivery(status) {
            const actualDate = readActualDeliveryDate(orderCode, order.actualDate);
            const delivered = Boolean(actualDate);
            const dateLabel = delivered
                ? `Effettiva: ${formatDemoDate(actualDate)}`
                : expectedDate ? `Prevista: ${formatDemoDate(expectedDate)}` : '';
            deliveryNode.textContent = [delivered ? 'Consegnata' : order.delivery, dateLabel].filter(Boolean).join(' · ') || '—';
            const canSetDeliveryDate = status === 'Confermato' && Boolean(expectedDate);
            deliveryDateLabel.classList.toggle('d-none', !canSetDeliveryDate);
            deliveryDateInput.classList.toggle('d-none', !canSetDeliveryDate);
            if (deliveryDateInput.value !== actualDate) deliveryDateInput.value = actualDate;
        }
        function updateOrderDetailStatus(status) {
            statusBadge.className = `badge rounded-pill order-status ${statusClass[status] || statusClass.Bozza}`;
            statusBadge.textContent = status;
            statusMeta.textContent = status;
            confirmButton.classList.toggle('d-none', status !== 'Bozza');
            paymentLink.classList.toggle('d-none', status !== 'Confermato');
            updateDelivery(status);
            note.textContent = status === 'Bozza'
                ? 'La bozza è pronta per essere confermata.'
                : status === 'Confermato'
                    ? 'Ordine confermato. Il pagamento non modifica questo stato.'
                    : status === 'Completato'
                        ? 'Ordine completato.'
                        : 'Bozza annullata.';
        }
        updateOrderDetailStatus(readOrderStatus(orderCode, order.status));
        confirmButton.addEventListener('click', () => {
            saveOrderStatus(orderCode, 'Confermato');
            updateOrderDetailStatus('Confermato');
            toast?.classList.add('show');
            window.setTimeout(() => toast?.classList.remove('show'), 3500);
        });
        deliveryDateInput.addEventListener('change', () => {
            if (readOrderStatus(orderCode, order.status) !== 'Confermato' || !expectedDate) return;
            if (deliveryDateInput.value) saveActualDeliveryDate(orderCode, deliveryDateInput.value);
            else sessionStorage.removeItem(deliveryDateStorageKey(orderCode));
            updateDelivery('Confermato');
        });
    }

    const checkoutForm = document.querySelector('#checkout-form');
    const checkoutTotalNode = document.querySelector('#checkout-order-total');
    const checkoutOrderLines = document.querySelector('#checkout-order-lines');
    let checkoutTotal = 0;
    if (checkoutForm && checkoutOrderLines) {
        const params = new URLSearchParams(window.location.search);
        const requestedCode = params.get('order') || 'O-0001';
        const order = demoOrders[requestedCode] || demoOrders['O-0001'];
        const orderCode = demoOrders[requestedCode] ? requestedCode : 'O-0001';
        if (params.get('confirmed') === '1') saveOrderStatus(orderCode, 'Confermato');
        const checkoutStatus = readOrderStatus(orderCode, order.status);
        const checkoutStatusNode = document.querySelector('#checkout-order-status');
        document.querySelector('#checkout-order-code').textContent = orderCode;
        checkoutStatusNode.className = `badge rounded-pill ${statusClass[checkoutStatus] || statusClass.Bozza}`;
        checkoutStatusNode.textContent = checkoutStatus;
        checkoutTotal = order.items.reduce((sum, item) => sum + item.unitPrice * item.quantity, 0);
        checkoutTotalNode.textContent = `€ ${pricePlaceholder}`;
        checkoutOrderLines.replaceChildren();
        order.items.forEach((item) => {
            const line = document.createElement('div');
            line.className = 'checkout-line';
            const details = document.createElement('div');
            const name = document.createElement('span');
            name.textContent = item.name;
            const options = document.createElement('small');
            options.textContent = `${item.options} · × ${item.quantity}`;
            details.append(name, options);
            const price = document.createElement('strong');
            price.textContent = `€ ${pricePlaceholder}`;
            line.append(details, price);
            checkoutOrderLines.append(line);
        });
    }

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
        paymentResidual.textContent = `€ ${pricePlaceholder}`;
    }
    paymentAmount?.addEventListener('input', updateResidual);
    updateResidual();
    checkoutForm?.addEventListener('submit', (event) => {
        event.preventDefault();
        const toast = document.querySelector('#demo-toast');
        if (!toast) return;
        const status = document.querySelector('#checkout-order-status');
        if (status) {
            status.className = `badge rounded-pill ${statusClass.Confermato}`;
            status.textContent = 'Confermato';
        }
        const params = new URLSearchParams(window.location.search);
        saveOrderStatus(params.get('order') || 'O-0001', 'Confermato');
        toast.classList.add('show');
        window.setTimeout(() => toast.classList.remove('show'), 3500);
    });
    document.querySelector('[data-toast-dismiss]')?.addEventListener('click', () => document.querySelector('#demo-toast')?.classList.remove('show'));
    document.querySelector('[data-order-toast-dismiss]')?.addEventListener('click', () => document.querySelector('#order-demo-toast')?.classList.remove('show'));

    const articlePrice = document.querySelector('#article-price');
    const articleEditForm = document.querySelector('[data-demo-article-edit]');
    const articleOptionSelect = document.querySelector('#article-option-to-associate');
    const articleOptionList = document.querySelector('#article-associated-options');
    const articleSlug = articleEditForm?.dataset.articleSlug;
    const articleAssociationsStorageKey = articleSlug ? `suquelmobile-demo-article-options-${articleSlug}` : null;

    function defaultArticleAssociations() {
        const colors = [...document.querySelectorAll('.article-color-choice')].map((choice) => ({
            characteristic: 'Colore', value: choice.value, surcharge: choice.dataset.surcharge || '0.00', isAvailable: true,
        }));
        const finishes = [...document.querySelectorAll('#article-finish option')].map((choice) => ({
            characteristic: 'Finitura', value: choice.dataset.articleOptionValue || choice.textContent.split(' · ')[0],
            surcharge: choice.dataset.surcharge || '0.00', isAvailable: true,
        }));
        return [...colors, ...finishes];
    }

    function readArticleAssociations() {
        if (!articleAssociationsStorageKey) return [];
        try {
            const stored = JSON.parse(sessionStorage.getItem(articleAssociationsStorageKey) || 'null');
            if (Array.isArray(stored)) return stored;
        } catch {
            // Corrupt demo state falls back to the options shown in the template.
        }
        const initial = defaultArticleAssociations();
        sessionStorage.setItem(articleAssociationsStorageKey, JSON.stringify(initial));
        return initial;
    }

    let articleAssociations = readArticleAssociations();

    function saveArticleAssociations() {
        if (articleAssociationsStorageKey) {
            sessionStorage.setItem(articleAssociationsStorageKey, JSON.stringify(articleAssociations));
        }
    }

    function articleAssociationFor(characteristic, value) {
        return articleAssociations.find((item) => optionKey(item) === optionKey({ characteristic, value }));
    }

    function formatDemoOptionPrice(value) {
        return Number(value || 0).toLocaleString('it-IT', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    function renderArticleAssociationControls() {
        if (!articleEditForm || !articleOptionSelect || !articleOptionList) return;
        const placeholder = document.createElement('option');
        placeholder.value = '';
        placeholder.textContent = 'Seleziona un’opzione';
        articleOptionSelect.replaceChildren(placeholder);
        const associatedKeys = new Set(articleAssociations.map(optionKey));
        readDemoOptions().filter((option) => !associatedKeys.has(optionKey(option))).forEach((option) => {
            const choice = document.createElement('option');
            choice.value = optionKey(option);
            choice.textContent = `${option.characteristic} · ${option.value}`;
            articleOptionSelect.append(choice);
        });

        articleOptionList.replaceChildren();
        if (!articleAssociations.length) {
            const row = articleOptionList.insertRow();
            const cell = row.insertCell();
            cell.colSpan = 3;
            cell.textContent = 'Nessuna opzione associata.';
            return;
        }
        articleAssociations.forEach((option, index) => {
            const row = articleOptionList.insertRow();
            const label = row.insertCell();
            label.textContent = `${option.characteristic} · ${option.value}`;

            const surchargeCell = row.insertCell();
            const surcharge = document.createElement('input');
            surcharge.className = 'form-control form-control-sm';
            surcharge.type = 'number';
            surcharge.min = '0';
            surcharge.step = '0.01';
            surcharge.value = option.surcharge || '0.00';
            surcharge.setAttribute('aria-label', `Sovrapprezzo ${option.value}`);
            surcharge.dataset.associationSurcharge = String(index);
            surchargeCell.append(surcharge);

            const availableCell = row.insertCell();
            const available = document.createElement('input');
            available.className = 'form-check-input';
            available.type = 'checkbox';
            available.checked = option.isAvailable !== false;
            available.setAttribute('aria-label', `${option.value} disponibile`);
            available.dataset.associationAvailable = String(index);
            availableCell.append(available);
        });
    }

    function updateArticleOptionDisplay() {
        if (!articleEditForm) return;
        const colorList = document.querySelector('.color-choice-list');
        colorList?.querySelectorAll('[data-demo-generated-option]').forEach((element) => element.remove());

        articleAssociations.filter((option) => option.characteristic === 'Colore').forEach((option, index) => {
            const exists = [...document.querySelectorAll('.article-color-choice')].some((choice) => choice.value === option.value);
            if (exists || !colorList) return;
            const input = document.createElement('input');
            input.className = 'btn-check article-color-choice';
            input.type = 'radio';
            input.name = 'article-color';
            input.id = `custom-article-color-${index}`;
            input.value = option.value;
            input.dataset.surcharge = option.surcharge || '0.00';
            input.dataset.swatch = '#87927b';
            input.dataset.demoGeneratedOption = '';
            const label = document.createElement('label');
            label.className = 'color-choice';
            label.htmlFor = input.id;
            label.dataset.demoGeneratedOption = '';
            label.innerHTML = '<span class="color-swatch" aria-hidden="true"></span><span class="color-choice-copy"><strong></strong><small></small></span>';
            label.querySelector('strong').textContent = option.value;
            colorList.append(input, label);
        });

        document.querySelectorAll('.article-color-choice').forEach((choice) => {
            const option = articleAssociationFor('Colore', choice.value);
            const available = Boolean(option && option.isAvailable !== false);
            choice.disabled = !available;
            choice.dataset.surcharge = option?.surcharge || '0.00';
            const label = document.querySelector(`label[for="${choice.id}"]`);
            if (label) {
                label.classList.toggle('d-none', !available);
                const price = label.querySelector('.color-choice-copy small');
                if (price && option) {
                    price.textContent = Number(option.surcharge || 0) === 0
                        ? 'Incluso'
                        : `+ € ${formatDemoOptionPrice(option.surcharge)}`;
                }
                label.querySelector('.color-swatch')?.style.setProperty('--swatch-color', choice.dataset.swatch || '#87927b');
            }
            if (!available) choice.checked = false;
        });
        const availableColors = [...document.querySelectorAll('.article-color-choice')].filter((choice) => !choice.disabled);
        document.querySelector('.color-option-group')?.classList.toggle('d-none', availableColors.length === 0);
        if (!availableColors.some((choice) => choice.checked) && availableColors[0]) {
            availableColors[0].checked = true;
            availableColors[0].dispatchEvent(new Event('change', { bubbles: true }));
        }

        const finishSelect = document.querySelector('#article-finish');
        finishSelect?.querySelectorAll('[data-demo-generated-option]').forEach((option) => option.remove());
        const finishes = articleAssociations.filter((option) => option.characteristic === 'Finitura');
        finishes.forEach((association) => {
            const exists = [...(finishSelect?.options || [])].some((option) => option.dataset.articleOptionValue === association.value);
            if (exists || !finishSelect) return;
            const choice = document.createElement('option');
            choice.value = optionKey(association);
            choice.dataset.articleOptionCharacteristic = 'Finitura';
            choice.dataset.articleOptionValue = association.value;
            choice.dataset.demoGeneratedOption = '';
            finishSelect.append(choice);
        });
        if (finishSelect) {
            [...finishSelect.options].forEach((choice) => {
                const value = choice.dataset.articleOptionValue || choice.textContent.split(' · ')[0];
                const association = articleAssociationFor('Finitura', value);
                choice.disabled = !association || association.isAvailable === false;
                choice.dataset.surcharge = association?.surcharge || '0.00';
                choice.textContent = Number(association?.surcharge || 0) === 0 && value === 'Standard'
                    ? `${value} · Inclusa`
                    : `${value} · + € ${formatDemoOptionPrice(association?.surcharge)}`;
            });
            const availableFinishes = [...finishSelect.options].filter((option) => !option.disabled);
            document.querySelector('.finish-option-group')?.classList.toggle('d-none', availableFinishes.length === 0);
            if (!availableFinishes.some((option) => option.selected) && availableFinishes[0]) {
                finishSelect.value = availableFinishes[0].value;
                finishSelect.dispatchEvent(new Event('change', { bubbles: true }));
            }
        }

        const extraOptions = document.querySelector('#article-extra-options');
        if (extraOptions) {
            extraOptions.replaceChildren();
            const characteristics = [...new Set(articleAssociations
                .filter((option) => !['Colore', 'Finitura'].includes(option.characteristic) && option.isAvailable !== false)
                .map((option) => option.characteristic))];
            characteristics.forEach((characteristic) => {
                const label = document.createElement('label');
                label.className = 'form-label mt-2';
                label.textContent = characteristic;
                const select = document.createElement('select');
                select.className = 'form-select';
                articleAssociations.filter((option) => option.characteristic === characteristic && option.isAvailable !== false).forEach((option) => {
                    const choice = document.createElement('option');
                    choice.value = option.value;
                    choice.textContent = `${option.value} · ${Number(option.surcharge || 0) === 0 ? 'Inclusa' : `+ € ${formatDemoOptionPrice(option.surcharge)}`}`;
                    select.append(choice);
                });
                extraOptions.append(label, select);
            });
        }
    }

    if (articleEditForm) {
        renderArticleAssociationControls();
        updateArticleOptionDisplay();
        document.querySelector('#associate-article-option')?.addEventListener('click', () => {
            const option = readDemoOptions().find((item) => optionKey(item) === articleOptionSelect.value);
            if (!option) return;
            articleAssociations.push({
                ...option,
                surcharge: document.querySelector('#article-option-surcharge').value || '0.00',
                isAvailable: document.querySelector('#article-option-available').checked,
            });
            saveArticleAssociations();
            renderArticleAssociationControls();
            updateArticleOptionDisplay();
        });
        articleOptionList?.addEventListener('change', (event) => {
            const surchargeIndex = event.target.dataset.associationSurcharge;
            const availableIndex = event.target.dataset.associationAvailable;
            if (surchargeIndex !== undefined) articleAssociations[Number(surchargeIndex)].surcharge = event.target.value || '0.00';
            if (availableIndex !== undefined) articleAssociations[Number(availableIndex)].isAvailable = event.target.checked;
            saveArticleAssociations();
            renderArticleAssociationControls();
            updateArticleOptionDisplay();
        });
        document.querySelector('#withdraw-article')?.addEventListener('click', () => {
            sessionStorage.setItem(articleWithdrawnStorageKey(articleSlug), '1');
            document.querySelector('#article-add-to-cart')?.classList.add('d-none');
            document.querySelector('#article-withdrawn-message')?.classList.remove('d-none');
            showAdminToast('Articolo ritirato dal catalogo nel mockup.');
            const withdrawButton = document.querySelector('#withdraw-article');
            if (withdrawButton) {
                withdrawButton.disabled = true;
                withdrawButton.textContent = 'Rimosso';
            }
        });
        if (isArticleWithdrawn(articleSlug)) {
            document.querySelector('#article-add-to-cart')?.classList.add('d-none');
            document.querySelector('#article-withdrawn-message')?.classList.remove('d-none');
            const withdrawButton = document.querySelector('#withdraw-article');
            if (withdrawButton) {
                withdrawButton.disabled = true;
                withdrawButton.textContent = 'Rimosso';
            }
        }
    }

    const reorderThreshold = document.querySelector('#article-reorder-threshold');
    const editReorderThreshold = document.querySelector('#edit-article-reorder-threshold');
    if (reorderThreshold) {
        const key = `suquelmobile-demo-reorder-threshold-${reorderThreshold.dataset.articleSlug}`;
        const savedThreshold = sessionStorage.getItem(key);
        if (savedThreshold && [...reorderThreshold.options].some((option) => option.value === savedThreshold)) {
            reorderThreshold.value = savedThreshold;
        }
        if (editReorderThreshold) editReorderThreshold.value = reorderThreshold.value;
        reorderThreshold.addEventListener('change', () => {
            sessionStorage.setItem(key, reorderThreshold.value);
            if (editReorderThreshold) editReorderThreshold.value = reorderThreshold.value;
        });
    }
    if (articlePrice) {
        const currentColor = document.querySelector('#article-current-color');
        const surchargeTotal = document.querySelector('#article-surcharge-total');
        document.querySelectorAll('.article-color-choice').forEach((choice) => {
            const label = document.querySelector(`label[for="${choice.id}"]`);
            label?.querySelector('.color-swatch')?.style.setProperty('--swatch-color', choice.dataset.swatch);
        });
        function updateArticleConfiguration() {
            const selectedColor = document.querySelector('.article-color-choice:checked');
            articlePrice.textContent = pricePlaceholder;
            if (surchargeTotal) surchargeTotal.textContent = `€ ${pricePlaceholder}`;
            if (currentColor && selectedColor) currentColor.textContent = selectedColor.value;
        }
        document.querySelectorAll('.article-color-choice').forEach((choice) => choice.addEventListener('change', updateArticleConfiguration));
        document.querySelector('#article-finish')?.addEventListener('change', updateArticleConfiguration);
        updateArticleConfiguration();
    }
})();
