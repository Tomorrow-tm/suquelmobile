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

    const demoOrders = {
        'O-2025-019': {
            customer: 'Marco Rinaldi', date: '13/06/2025', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [
                { name: 'Divano Nuvola', options: 'Verde salvia · Tessuto', quantity: 1, unitPrice: 1890, slug: 'divano-nuvola', image: 'https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=300&q=80' },
                { name: 'Poltrona Olmo', options: 'Sabbia · Lino', quantity: 2, unitPrice: 690, slug: 'poltrona-olmo', image: 'https://images.unsplash.com/photo-1503602642458-232111445657?auto=format&fit=crop&w=300&q=80' },
                { name: 'Lampada Lume', options: 'Nero opaco', quantity: 1, unitPrice: 260, slug: 'lampada-lume', image: 'https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=300&q=80' },
            ],
        },
        'O-2025-018': {
            customer: 'Elena Ferri', date: '12/06/2025', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [
                { name: 'Divano Nuvola', options: 'Verde salvia · Tessuto', quantity: 1, unitPrice: 1890, slug: 'divano-nuvola', image: 'https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=300&q=80' },
                { name: 'Poltrona Olmo', options: 'Sabbia · Lino', quantity: 1, unitPrice: 690, slug: 'poltrona-olmo', image: 'https://images.unsplash.com/photo-1503602642458-232111445657?auto=format&fit=crop&w=300&q=80' },
            ],
        },
        'O-2025-017': {
            customer: 'Studio Arco S.r.l.', date: '10/06/2025', status: 'Confermato', paid: 1500, delivery: 'Da programmare',
            items: [
                { name: 'Poltrona Olmo', options: 'Sabbia · Lino', quantity: 1, unitPrice: 690, slug: 'poltrona-olmo', image: 'https://images.unsplash.com/photo-1503602642458-232111445657?auto=format&fit=crop&w=300&q=80' },
                { name: 'Letto Aria', options: 'Grigio perla · Tessuto', quantity: 1, unitPrice: 1490, slug: 'letto-aria', image: 'https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=300&q=80' },
                { name: 'Madia Levante', options: 'Noce chiaro', quantity: 1, unitPrice: 980, slug: 'madia-levante', image: 'https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=300&q=80' },
                { name: 'Tavolo Nord', options: 'Rovere naturale', quantity: 1, unitPrice: 1140, slug: 'tavolo-nord', image: 'https://images.unsplash.com/photo-1604578762246-41134e37f9cc?auto=format&fit=crop&w=300&q=80' },
            ],
        },
        'O-2025-016': {
            customer: 'Paolo De Luca', date: '08/06/2025', status: 'Completato', paid: 690, delivery: 'Consegnato',
            items: [{ name: 'Poltrona Olmo', options: 'Sabbia · Lino', quantity: 1, unitPrice: 690, slug: 'poltrona-olmo', image: 'https://images.unsplash.com/photo-1503602642458-232111445657?auto=format&fit=crop&w=300&q=80' }],
        },
        'O-2025-015': {
            customer: 'Casa Verde S.p.A.', date: '05/06/2025', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [{ name: 'Tavolo Nord', options: 'Rovere naturale', quantity: 1, unitPrice: 1140, slug: 'tavolo-nord', image: 'https://images.unsplash.com/photo-1604578762246-41134e37f9cc?auto=format&fit=crop&w=300&q=80' }],
        },
        'O-2025-014': {
            customer: 'Elena Ferri', date: '03/06/2025', status: 'Completato', paid: 260, delivery: 'Consegnato',
            items: [{ name: 'Lampada Lume', options: 'Nero opaco', quantity: 1, unitPrice: 260, slug: 'lampada-lume', image: 'https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=300&q=80' }],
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
    const cartStatus = document.querySelector('#cart-order-status');
    if (cartStatus) {
        const status = readOrderStatus('O-2025-019', 'Bozza');
        cartStatus.className = `badge rounded-pill ${statusClass[status] || statusClass.Bozza}`;
        cartStatus.textContent = status;
    }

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
        document.querySelectorAll('#orders-table tr').forEach((row) => {
            row.classList.toggle('d-none', Boolean(value) && row.dataset.status !== value);
        });
    }
    document.querySelectorAll('#orders-table tr[data-order-code]').forEach((row) => {
        paintOrderRow(row, readOrderStatus(row.dataset.orderCode, row.dataset.status));
    });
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
        const order = demoOrders[requestedCode] || demoOrders['O-2025-019'];
        const orderCode = demoOrders[requestedCode] ? requestedCode : 'O-2025-019';
        const detailItems = document.querySelector('#order-detail-items');
        const total = order.items.reduce((sum, item) => sum + item.unitPrice * item.quantity, 0);
        const quantity = order.items.reduce((sum, item) => sum + item.quantity, 0);
        document.querySelector('#order-detail-code-top').textContent = orderCode;
        document.querySelector('#order-summary-code').textContent = orderCode;
        document.querySelector('#order-detail-customer').textContent = order.customer;
        document.querySelector('#order-detail-date').textContent = order.date;
        document.querySelector('#order-detail-quantity').textContent = `${quantity} ${quantity === 1 ? 'articolo' : 'articoli'}`;
        document.querySelector('#order-detail-paid').textContent = `€ ${formatEuro(order.paid)}`;
        document.querySelector('#order-detail-residual').textContent = `€ ${formatEuro(Math.max(0, total - order.paid))}`;
        document.querySelector('#order-detail-delivery').textContent = order.delivery;
        document.querySelector('#order-detail-total').textContent = `€ ${formatEuro(total)}`;
        detailItems.replaceChildren();
        order.items.forEach((item) => {
            const row = document.createElement('article');
            row.className = 'cart-item order-detail-item';
            const imageLink = document.createElement('a');
            imageLink.className = 'cart-item-image';
            imageLink.href = `/mockups/articoli/${item.slug}/`;
            imageLink.setAttribute('aria-label', `Apri ${item.name}`);
            const image = document.createElement('img');
            image.src = item.image;
            image.alt = item.name;
            imageLink.append(image);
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
            lineTotal.textContent = `€ ${formatEuro(item.unitPrice * item.quantity)}`;
            row.append(imageLink, info, itemQuantity, lineTotal);
            detailItems.append(row);
        });

        const statusBadge = document.querySelector('#order-detail-status');
        const statusMeta = document.querySelector('#order-detail-status-meta');
        const note = document.querySelector('#order-detail-note');
        const confirmButton = document.querySelector('#order-confirm-button');
        const paymentLink = document.querySelector('#order-payment-link');
        const toast = document.querySelector('#order-demo-toast');
        function updateOrderDetailStatus(status) {
            statusBadge.className = `badge rounded-pill order-status ${statusClass[status] || statusClass.Bozza}`;
            statusBadge.textContent = status;
            statusMeta.textContent = status;
            confirmButton.classList.toggle('d-none', status !== 'Bozza');
            paymentLink.classList.toggle('d-none', status !== 'Confermato');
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
    }

    const checkoutForm = document.querySelector('#checkout-form');
    const checkoutTotalNode = document.querySelector('#checkout-order-total');
    const checkoutOrderLines = document.querySelector('#checkout-order-lines');
    let checkoutTotal = 3530;
    if (checkoutForm && checkoutOrderLines) {
        const params = new URLSearchParams(window.location.search);
        const requestedCode = params.get('order') || 'O-2025-019';
        const order = demoOrders[requestedCode] || demoOrders['O-2025-019'];
        const orderCode = demoOrders[requestedCode] ? requestedCode : 'O-2025-019';
        if (params.get('confirmed') === '1') saveOrderStatus(orderCode, 'Confermato');
        const checkoutStatus = readOrderStatus(orderCode, order.status);
        const checkoutStatusNode = document.querySelector('#checkout-order-status');
        document.querySelector('#checkout-order-code').textContent = orderCode;
        checkoutStatusNode.className = `badge rounded-pill ${statusClass[checkoutStatus] || statusClass.Bozza}`;
        checkoutStatusNode.textContent = checkoutStatus;
        checkoutTotal = order.items.reduce((sum, item) => sum + item.unitPrice * item.quantity, 0);
        checkoutTotalNode.textContent = `€ ${formatEuro(checkoutTotal)}`;
        checkoutOrderLines.replaceChildren();
        order.items.forEach((item) => {
            const line = document.createElement('div');
            line.className = 'checkout-line';
            const description = document.createElement('span');
            description.textContent = item.name;
            const count = document.createElement('small');
            count.textContent = ` × ${item.quantity}`;
            description.append(count);
            const price = document.createElement('strong');
            price.textContent = `€ ${formatEuro(item.unitPrice * item.quantity)}`;
            line.append(description, price);
            checkoutOrderLines.append(line);
        });
        const amountField = document.querySelector('#payment-amount');
        if (amountField) amountField.value = checkoutTotal.toFixed(2);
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
        paymentResidual.textContent = `€ ${formatEuro(Math.max(0, checkoutTotal - Number(paymentAmount.value || 0)))}`;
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
        saveOrderStatus(params.get('order') || 'O-2025-019', 'Confermato');
        toast.classList.add('show');
        window.setTimeout(() => toast.classList.remove('show'), 3500);
    });
    document.querySelector('[data-toast-dismiss]')?.addEventListener('click', () => document.querySelector('#demo-toast')?.classList.remove('show'));
    document.querySelector('[data-order-toast-dismiss]')?.addEventListener('click', () => document.querySelector('#order-demo-toast')?.classList.remove('show'));

    const articlePrice = document.querySelector('#article-price');
    if (articlePrice) {
        const basePrice = Number(articlePrice.dataset.basePrice || 0);
        const currentColor = document.querySelector('#article-current-color');
        const surchargeTotal = document.querySelector('#article-surcharge-total');
        const finishSelect = document.querySelector('#article-finish');
        document.querySelectorAll('.article-color-choice').forEach((choice) => {
            const label = document.querySelector(`label[for="${choice.id}"]`);
            label?.querySelector('.color-swatch')?.style.setProperty('--swatch-color', choice.dataset.swatch);
        });
        function updateArticleConfiguration() {
            const selectedColor = document.querySelector('.article-color-choice:checked');
            const selectedFinish = finishSelect?.selectedOptions[0];
            const colorSurcharge = Number(selectedColor?.dataset.surcharge || 0);
            const finishSurcharge = Number(selectedFinish?.dataset.surcharge || 0);
            const surcharge = colorSurcharge + finishSurcharge;
            articlePrice.textContent = formatEuro(basePrice + surcharge);
            if (surchargeTotal) surchargeTotal.textContent = `€ ${formatEuro(surcharge)}`;
            if (currentColor && selectedColor) currentColor.textContent = selectedColor.value;
        }
        document.querySelectorAll('.article-color-choice').forEach((choice) => choice.addEventListener('change', updateArticleConfiguration));
        finishSelect?.addEventListener('change', updateArticleConfiguration);
        updateArticleConfiguration();
    }
})();
