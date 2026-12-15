(() => {
    const pricePlaceholder = 'XX,XX';
    const demoArticles = {
        'divano-nuvola': { defaultColor: 'Verde salvia', stock: 2, reorderThreshold: 4 },
        'poltrona-olmo': { defaultColor: 'Sabbia', stock: 1, reorderThreshold: 2 },
        'tavolo-nord': { defaultColor: 'Rovere naturale', stock: 3, reorderThreshold: 5 },
        'letto-aria': { defaultColor: 'Grigio perla', stock: 0, reorderThreshold: 1 },
        'lampada-lume': { defaultColor: 'Nero opaco', stock: 4, reorderThreshold: 3 },
        'madia-levante': { defaultColor: 'Noce chiaro', stock: 2, reorderThreshold: 2 },
    };

    const cards = [...document.querySelectorAll('.product-card-wrap')];
    const search = document.querySelector('#catalog-search');
    const kind = document.querySelector('#catalog-kind');
    const lowStockFilter = document.querySelector('#catalog-low-stock');
    const filters = [...document.querySelectorAll('.catalog-filter')];
    const empty = document.querySelector('#catalog-empty');
    const stockFeedback = document.querySelector('#catalog-stock-feedback');

    const stockFormTemplate = document.querySelector('#stock-receipt-form-template');
    cards.forEach((card) => {
        const slot = card.querySelector('[data-stock-receipt-slot]');
        const slug = card.dataset.articleSlug;
        const article = demoArticles[slug];
        if (!slot || !article || !stockFormTemplate) return;

        slot.append(stockFormTemplate.content.cloneNode(true));
        const form = slot.querySelector('[data-stock-arrival]');
        const input = form.elements.quantity;
        const articleName = card.querySelector('.card-title')?.textContent.trim() || 'Articolo';
        input.setAttribute('aria-label', `Nuovi pezzi arrivati per ${articleName}`);
        form.addEventListener('submit', (event) => {
            event.preventDefault();
            const quantity = Number.parseInt(input.value, 10);
            if (!Number.isInteger(quantity) || quantity < 1) return;

            article.stock += quantity;
            const remainsUnderstock = article.stock < article.reorderThreshold;
            stockFeedback.textContent = `Demo: giacenza di ${articleName} aggiornata a ${article.stock} pz.${remainsUnderstock ? '' : ' Articolo rimosso dal filtro Sottoscorta.'}`;
            stockFeedback.classList.remove('d-none');
            form.reset();
            filterCatalog();
        });
    });

    function filterCatalog() {
        if (!cards.length) return;
        const selectedCategories = filters.filter((item) => item.checked).map((item) => item.value);
        const term = (search?.value || '').trim().toLocaleLowerCase('it');
        const showUnderstockOnly = Boolean(lowStockFilter?.checked);
        let visible = 0;
        cards.forEach((card) => {
            const article = demoArticles[card.dataset.articleSlug];
            const isUnderstock = Boolean(article && article.stock < article.reorderThreshold);
            const matchesCategory = !selectedCategories.length || selectedCategories.includes(card.dataset.category);
            const matchesKind = !kind?.value || kind.value === card.dataset.kind;
            const matchesSearch = !term || card.dataset.search.includes(term);
            const show = matchesCategory && matchesKind && matchesSearch && (!showUnderstockOnly || isUnderstock);
            card.classList.toggle('d-none', !show);
            card.querySelector('.product-price')?.classList.toggle('d-none', showUnderstockOnly && isUnderstock);
            const stockSlot = card.querySelector('[data-stock-receipt-slot]');
            stockSlot?.classList.toggle('d-none', !(showUnderstockOnly && isUnderstock));
            const stockSummary = stockSlot?.querySelector('[data-stock-summary]');
            if (stockSummary && article) {
                stockSummary.textContent = `Giacenza demo: ${article.stock} pz · Soglia di riordino: ${article.reorderThreshold} pz`;
            }
            if (show) visible += 1;
        });
        if (empty) {
            empty.textContent = showUnderstockOnly
                ? 'Nessun articolo è sotto la soglia di riordino.'
                : 'Nessun articolo corrisponde ai filtri selezionati.';
        }
        empty?.classList.toggle('d-none', visible !== 0);
    }
    filters.forEach((item) => item.addEventListener('change', filterCatalog));
    kind?.addEventListener('change', filterCatalog);
    lowStockFilter?.addEventListener('change', filterCatalog);
    search?.addEventListener('input', filterCatalog);
    document.querySelector('#filter-reset')?.addEventListener('click', () => {
        filters.forEach((item) => { item.checked = false; });
        if (kind) kind.value = '';
        if (search) search.value = '';
        if (lowStockFilter) lowStockFilter.checked = false;
        filterCatalog();
    });
    filterCatalog();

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
    function getDemoArticleSlug(item) {
        if (item.slug && demoArticles[item.slug]) return item.slug;
        const firstOption = String(item.options || '').split(' · ')[0];
        return Object.keys(demoArticles).find(
            (slug) => demoArticles[slug].defaultColor === firstOption
        ) || 'divano-nuvola';
    }
    function getDemoArticleStock(item) {
        const stock = Number(item.stock);
        return Number.isFinite(stock) && item.stock !== undefined
            ? stock
            : demoArticles[getDemoArticleSlug(item)].stock;
    }
    function isCustomizedLine(item) {
        if (typeof item.isCustomized === 'boolean') return item.isCustomized;
        const article = demoArticles[getDemoArticleSlug(item)];
        const options = String(item.options || '').split(' · ').filter(Boolean);
        return options.some((option) => ![
            article.defaultColor, 'Materiale', 'Standard',
        ].includes(option));
    }
    function getRequiredBaseQuantity(order, item) {
        const articleSlug = getDemoArticleSlug(item);
        return order.items.reduce((quantity, line) => {
            if (isCustomizedLine(line) || getDemoArticleSlug(line) !== articleSlug) return quantity;
            return quantity + Number(line.quantity || 0);
        }, 0);
    }
    const demoOrders = {
        'O-0001': {
            customer: 'Nome Cognome', customerCode: 'C-1048', date: 'GG/MM/AAAA', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [
                { name: 'Nome Prodotto', options: 'Verde salvia · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Sabbia · Materiale', quantity: 2, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Nero opaco', quantity: 1, unitPrice: 0 },
            ],
        },
        'O-0002': {
            customer: 'Nome Cognome', customerCode: 'C-1047', date: 'GG/MM/AAAA', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [
                { name: 'Nome Prodotto', options: 'Verde salvia · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', options: 'Sabbia · Materiale', quantity: 1, unitPrice: 0 },
            ],
        },
        'O-0003': {
            customer: 'Nome Cognome', customerCode: 'C-1046', date: 'GG/MM/AAAA', status: 'Confermato', paid: 0, delivery: 'In transito', expectedDate: dateOffsetValue(7),
            items: [
                { name: 'Nome Prodotto', slug: 'poltrona-olmo', isCustomized: false, stock: 1, options: 'Sabbia · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', slug: 'letto-aria', isCustomized: false, stock: 0, options: 'Grigio perla · Materiale', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', slug: 'madia-levante', isCustomized: true, options: 'Noce chiaro', quantity: 1, unitPrice: 0 },
                { name: 'Nome Prodotto', slug: 'tavolo-nord', isCustomized: true, options: 'Rovere naturale', quantity: 1, unitPrice: 0 },
            ],
        },
        'O-0004': {
            customer: 'Nome Cognome', customerCode: 'C-1045', date: 'GG/MM/AAAA', status: 'Completato', paid: 0, delivery: 'Consegnata',
            items: [{ name: 'Nome Prodotto', options: 'Sabbia · Materiale', quantity: 1, unitPrice: 0 }],
        },
        'O-0005': {
            customer: 'Nome Cognome', customerCode: 'C-1048', date: 'GG/MM/AAAA', status: 'Bozza', paid: 0, delivery: 'Da definire',
            items: [{ name: 'Nome Prodotto', options: 'Rovere naturale', quantity: 1, unitPrice: 0 }],
        },
        'O-0006': {
            customer: 'Nome Cognome', customerCode: 'C-1047', date: 'GG/MM/AAAA', status: 'Completato', paid: 0, delivery: 'Consegnata',
            items: [{ name: 'Nome Prodotto', options: 'Nero opaco', quantity: 1, unitPrice: 0 }],
        },
    };
    const storedOrdersStorageKey = 'suquelmobile-demo-orders';
    function readStoredOrders() {
        try {
            const stored = JSON.parse(sessionStorage.getItem(storedOrdersStorageKey) || '{}');
            return stored && typeof stored === 'object' ? stored : {};
        } catch {
            return {};
        }
    }
    function saveStoredOrders(orders) {
        sessionStorage.setItem(storedOrdersStorageKey, JSON.stringify(orders));
    }
    function getDemoOrder(code) {
        return readStoredOrders()[code] || demoOrders[code] || null;
    }
    function saveDemoOrder(code, order) {
        const stored = readStoredOrders();
        stored[code] = order;
        saveStoredOrders(stored);
    }
    function createDemoOrder(customerCode, customerName) {
        const stored = readStoredOrders();
        const knownCodes = [...Object.keys(demoOrders), ...Object.keys(stored)];
        const nextId = knownCodes.reduce((largest, code) => {
            const match = code.match(/^O-(\d+)$/);
            return match ? Math.max(largest, Number(match[1])) : largest;
        }, 0) + 1;
        const code = `O-${String(nextId).padStart(4, '0')}`;
        stored[code] = {
            customer: customerName,
            customerCode,
            date: 'GG/MM/AAAA',
            status: 'Bozza',
            paid: 0,
            delivery: 'Da definire',
            items: [],
        };
        saveStoredOrders(stored);
        return code;
    }

    const statusClass = {
        Bozza: 'text-bg-secondary',
        Confermato: 'text-bg-primary',
        Completato: 'text-bg-success',
        Annullato: 'text-bg-secondary',
    };
    const procurementStatus = {
        TO_ORDER: { label: 'Da ordinare', buttonClass: 'btn-outline-warning' },
        ORDERED: { label: 'Ordinato', buttonClass: 'btn-outline-primary' },
        AVAILABLE: { label: 'Disponibile', buttonClass: 'btn-outline-success' },
    };
    const nextProcurementStatus = {
        TO_ORDER: 'ORDERED',
        ORDERED: 'AVAILABLE',
        AVAILABLE: 'TO_ORDER',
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
    const ordersTable = document.querySelector('#orders-table');
    if (ordersTable) {
        Object.entries(readStoredOrders()).forEach(([code, order]) => {
            if (ordersTable.querySelector(`[data-order-code="${CSS.escape(code)}"]`)) return;
            const row = ordersTable.insertRow();
            row.dataset.orderCode = code;
            row.dataset.customerCode = order.customerCode || '';
            row.dataset.status = order.status || 'Bozza';
            row.insertCell().className = 'table-code';
            row.cells[0].textContent = code;
            row.insertCell().textContent = order.date || 'GG/MM/AAAA';
            row.insertCell().innerHTML = '';
            row.cells[2].textContent = order.customer || 'Cliente';
            row.insertCell().textContent = `€ ${pricePlaceholder}`;
            const statusCell = row.insertCell();
            const badge = document.createElement('span');
            badge.className = 'badge rounded-pill order-status';
            badge.textContent = order.status || 'Bozza';
            statusCell.append(badge);
            const actions = row.insertCell();
            actions.className = 'text-end';
            const detailLink = document.createElement('a');
            detailLink.className = 'btn btn-sm btn-outline-secondary';
            detailLink.href = `/mockups/ordini/${encodeURIComponent(code)}/`;
            detailLink.textContent = 'Dettaglio';
            actions.append(detailLink);
            if ((order.status || 'Bozza') === 'Bozza') {
                const cancelButton = document.createElement('button');
                cancelButton.className = 'btn btn-sm btn-outline-secondary ms-1';
                cancelButton.type = 'button';
                cancelButton.dataset.cancelDraft = '';
                cancelButton.textContent = 'Annulla';
                actions.append(cancelButton);
            }
        });
    }
    const createOrderLink = document.querySelector('#create-order-link');
    const filteredCustomerCode = new URLSearchParams(window.location.search).get('cliente');
    if (createOrderLink && filteredCustomerCode) {
        createOrderLink.addEventListener('click', (event) => {
            event.preventDefault();
            const customerOrder = ordersTable?.querySelector(
                `[data-customer-code="${CSS.escape(filteredCustomerCode)}"]`
            );
            const customerName = customerOrder?.cells[2].textContent.trim() || 'Nome Cognome';
            const orderCode = createDemoOrder(filteredCustomerCode, customerName);
            window.location.href = `/mockups/ordini/${encodeURIComponent(orderCode)}/`;
        });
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
        const orderCode = getDemoOrder(requestedCode) ? requestedCode : 'O-0001';
        const order = getDemoOrder(orderCode) || demoOrders['O-0001'];
        let currentStatus = readOrderStatus(orderCode, order.status);
        let expectedDate = readExpectedDeliveryDate(orderCode, order.expectedDate);
        const detailItems = document.querySelector('#order-detail-items');
        const addArticlesLink = document.querySelector('#order-add-articles-link');
        const confirmButton = document.querySelector('#order-confirm-button');
        const shipmentPanel = document.querySelector('#order-shipment-panel');
        const paymentPanel = document.querySelector('#order-payment-panel');
        const shipmentForm = document.querySelector('#order-shipment-form');
        const paymentForm = document.querySelector('#order-payment-form');
        const paymentHistory = document.querySelector('#order-payment-history');
        const toast = document.querySelector('#order-demo-toast');
        const toastMessage = toast?.querySelector('.toast-body');
        const addArticlesUrl = addArticlesLink?.dataset.catalogUrl || '/mockups/catalogo/';
        if (addArticlesLink) addArticlesLink.href = `${addArticlesUrl}?ordine=${encodeURIComponent(orderCode)}`;
        const orderBackLink = document.querySelector('#order-back-to-list');
        if (orderBackLink && order.customerCode) {
            orderBackLink.href = `/mockups/ordini/?cliente=${encodeURIComponent(order.customerCode)}`;
        }
        document.querySelector('#order-detail-code-top').textContent = orderCode;
        document.querySelector('#order-summary-code').textContent = orderCode;
        document.querySelector('#order-detail-customer').textContent = order.customer;
        document.querySelector('#order-detail-date').textContent = order.date;
        document.querySelector('#order-detail-paid').textContent = `€ ${pricePlaceholder}`;
        document.querySelector('#order-detail-residual').textContent = `€ ${pricePlaceholder}`;
        document.querySelector('#order-detail-total').textContent = `€ ${pricePlaceholder}`;
        function saveCurrentOrder() {
            saveDemoOrder(orderCode, order);
        }
        function showOrderToast(message) {
            if (toastMessage) toastMessage.textContent = message;
            toast?.classList.add('show');
            window.setTimeout(() => toast?.classList.remove('show'), 3500);
        }
        function formatDemoCurrency(amount) {
            return new Intl.NumberFormat('it-IT', {
                style: 'currency', currency: 'EUR', minimumFractionDigits: 2,
            }).format(amount);
        }
        const paymentMethodLabels = {
            BANK_TRANSFER: 'Bonifico', CARD: 'Carta', CASH: 'Contanti', CHEQUE: 'Assegno',
        };
        function getPaidAmount() {
            if (Array.isArray(order.payments) && order.payments.length) {
                return order.payments.reduce((sum, payment) => sum + Number(payment.amount || 0), 0);
            }
            return Number(order.paid || 0);
        }
        function updatePaymentSummary() {
            const paid = getPaidAmount();
            document.querySelector('#order-detail-paid').textContent = paid > 0
                ? formatDemoCurrency(paid)
                : `€ ${pricePlaceholder}`;
            if (paymentHistory) {
                paymentHistory.replaceChildren();
                (order.payments || []).forEach((payment) => {
                    const entry = document.createElement('div');
                    entry.className = 'order-payment-entry';
                    entry.textContent = `${formatDemoCurrency(Number(payment.amount))} · ${paymentMethodLabels[payment.method] || payment.method}`;
                    paymentHistory.append(entry);
                });
            }
        }
        const savedShipment = order.shipment;
        if (savedShipment && shipmentForm) {
            shipmentForm.elements.street.value = savedShipment.street || '';
            shipmentForm.elements.street_number.value = savedShipment.street_number || '';
            shipmentForm.elements.postal_code.value = savedShipment.postal_code || '';
            shipmentForm.elements.city.value = savedShipment.city || '';
        }
        if (shipmentForm?.elements.expected_date) shipmentForm.elements.expected_date.value = expectedDate || '';
        updatePaymentSummary();
        function renderOrderItems() {
            detailItems.replaceChildren();
            const heading = document.querySelector('.order-detail-table-heading');
            const isDraft = currentStatus === 'Bozza';
            const isConfirmed = currentStatus === 'Confermato';
            const hasItems = order.items.length > 0;
            heading?.classList.toggle('d-none', !hasItems);
            addArticlesLink?.classList.toggle('d-none', !isDraft);
            if (confirmButton) confirmButton.disabled = !isDraft || !hasItems;
            const quantity = order.items.reduce((sum, item) => sum + Number(item.quantity || 0), 0);
            document.querySelector('#order-detail-quantity').textContent = `${quantity} ${quantity === 1 ? 'articolo' : 'articoli'}`;
            order.items.forEach((item, index) => {
                const row = document.createElement('article');
                row.className = 'cart-item order-detail-item';
                row.dataset.lineIndex = String(index);
                const image = document.createElement('div');
                image.className = 'cart-item-image photo-placeholder';
                image.setAttribute('role', 'img');
                image.setAttribute('aria-label', `Spazio per la foto: ${item.name}`);
                const info = document.createElement('div');
                info.className = 'cart-item-info';
                const name = document.createElement('span');
                name.className = 'cart-item-name';
                name.textContent = item.name;
                const options = document.createElement('span');
                options.textContent = item.options || 'Standard';
                if (isConfirmed) {
                    const lineStatus = procurementStatus[item.procurementStatus]
                        ? item.procurementStatus
                        : 'TO_ORDER';
                    const statusDetails = procurementStatus[lineStatus];
                    const statusRow = document.createElement('div');
                    statusRow.className = 'd-flex align-items-center gap-2 flex-wrap';
                    const statusButton = document.createElement('button');
                    statusButton.type = 'button';
                    statusButton.className = `btn btn-sm ${statusDetails.buttonClass}`;
                    statusButton.dataset.lineProcurementStatus = '';
                    statusButton.textContent = statusDetails.label;
                    statusButton.setAttribute('aria-label', `Stato articolo: ${statusDetails.label}`);
                    if (lineStatus === 'ORDERED' && !item.expectedArrivalDate) {
                        statusButton.disabled = true;
                    }
                    statusRow.append(statusButton);

                    if (lineStatus === 'ORDERED') {
                        const arrivalDate = document.createElement('input');
                        arrivalDate.type = 'date';
                        arrivalDate.className = 'form-control form-control-sm w-auto';
                        arrivalDate.dataset.lineArrivalDate = '';
                        arrivalDate.value = item.expectedArrivalDate || '';
                        arrivalDate.setAttribute('aria-label', 'Data prevista di arrivo');
                        statusRow.append(arrivalDate);
                    }
                    if (item.stockError) {
                        const stockError = document.createElement('span');
                        stockError.className = 'small text-danger';
                        stockError.textContent = item.stockError;
                        statusRow.append(stockError);
                    }
                    info.append(name, statusRow);
                } else {
                    info.append(name, options);
                }
                const itemQuantity = isDraft ? document.createElement('input') : document.createElement('span');
                itemQuantity.className = isDraft ? 'form-control form-control-sm order-line-quantity' : 'order-item-quantity';
                itemQuantity.setAttribute('aria-label', 'Quantità articolo');
                if (isDraft) {
                    itemQuantity.type = 'number';
                    itemQuantity.min = '1';
                    itemQuantity.value = item.quantity;
                } else {
                    itemQuantity.textContent = item.quantity;
                }
                const lineTotal = document.createElement('div');
                lineTotal.className = 'cart-line-total';
                lineTotal.append(document.createTextNode(`€ ${pricePlaceholder}`));
                if (isDraft) {
                    const lineActions = document.createElement('div');
                    lineActions.className = 'order-line-actions d-flex justify-content-end gap-2';
                    const modify = document.createElement('a');
                    modify.className = 'remove-item';
                    modify.textContent = 'Modifica';
                    const articleDetailUrl = orderDetail.dataset.articleDetailUrl.replace(
                        'divano-nuvola', encodeURIComponent(getDemoArticleSlug(item))
                    );
                    modify.href = `${articleDetailUrl}?ordine=${encodeURIComponent(orderCode)}&riga=${index}`;
                    lineActions.append(modify);
                    const remove = document.createElement('button');
                    remove.type = 'button';
                    remove.className = 'remove-item';
                    remove.dataset.removeOrderLine = '';
                    remove.textContent = 'Rimuovi';
                    lineActions.append(remove);
                    lineTotal.append(lineActions);
                }
                row.append(image, info, itemQuantity, lineTotal);
                detailItems.append(row);
            });
        }
        renderOrderItems();
        detailItems.addEventListener('change', (event) => {
            const lineIndex = Number(event.target.closest('[data-line-index]')?.dataset.lineIndex);
            if (event.target.matches('.order-line-quantity')) {
                order.items[lineIndex].quantity = Math.max(1, Number.parseInt(event.target.value || '1', 10));
            } else if (event.target.matches('[data-line-arrival-date]')) {
                order.items[lineIndex].expectedArrivalDate = event.target.value;
            } else {
                return;
            }
            saveCurrentOrder();
            renderOrderItems();
        });
        detailItems.addEventListener('click', (event) => {
            const statusButton = event.target.closest('[data-line-procurement-status]');
            if (statusButton) {
                if (currentStatus !== 'Confermato') return;
                const index = Number(statusButton.closest('[data-line-index]').dataset.lineIndex);
                const item = order.items[index];
                const lineStatus = procurementStatus[item.procurementStatus]
                    ? item.procurementStatus
                    : 'TO_ORDER';
                if (lineStatus === 'ORDERED' && !item.expectedArrivalDate) return;
                const nextStatus = nextProcurementStatus[lineStatus];
                if (nextStatus === 'AVAILABLE' && !isCustomizedLine(item)) {
                    const requiredQuantity = getRequiredBaseQuantity(order, item);
                    const availableStock = getDemoArticleStock(item);
                    if (availableStock < requiredQuantity) {
                        item.stockError = `Giacenza insufficiente: ${availableStock} disponibili, ${requiredQuantity} richiesti.`;
                        renderOrderItems();
                        return;
                    }
                }
                item.procurementStatus = nextStatus;
                item.stockError = '';
                if (item.procurementStatus === 'AVAILABLE' || item.procurementStatus === 'TO_ORDER') {
                    item.expectedArrivalDate = '';
                }
                saveCurrentOrder();
                renderOrderItems();
                return;
            }
            if (!event.target.closest('[data-remove-order-line]')) return;
            const index = Number(event.target.closest('[data-line-index]').dataset.lineIndex);
            order.items.splice(index, 1);
            saveCurrentOrder();
            renderOrderItems();
        });

        const statusBadge = document.querySelector('#order-detail-status');
        const statusMeta = document.querySelector('#order-detail-status-meta');
        const deliveryDateInput = document.querySelector('#order-delivery-date');
        const deliveryDateLabel = document.querySelector('#order-delivery-date-label');
        const deliveryNode = document.querySelector('#order-detail-delivery');
        function updateDelivery(status) {
            const actualDate = readActualDeliveryDate(orderCode, order.actualDate);
            const delivered = Boolean(actualDate);
            const dateLabel = delivered
                ? `Effettiva: ${formatDemoDate(actualDate)}`
                : expectedDate ? `Prevista: ${formatDemoDate(expectedDate)}` : '';
            const shipment = order.shipment;
            const address = shipment
                ? `${shipment.street} ${shipment.street_number}, ${shipment.postal_code} ${shipment.city}`
                : '';
            deliveryNode.textContent = [delivered ? 'Consegnata' : order.delivery, address, dateLabel]
                .filter(Boolean).join(' · ') || '—';
            const canSetDeliveryDate = status === 'Confermato' && Boolean(expectedDate);
            deliveryDateLabel.classList.toggle('d-none', !canSetDeliveryDate);
            deliveryDateInput.classList.toggle('d-none', !canSetDeliveryDate);
            if (deliveryDateInput.value !== actualDate) deliveryDateInput.value = actualDate;
        }
        function updateOrderDetailStatus(status) {
            currentStatus = status;
            statusBadge.className = `badge rounded-pill order-status ${statusClass[status] || statusClass.Bozza}`;
            statusBadge.textContent = status;
            statusMeta.textContent = status;
            confirmButton.classList.toggle('d-none', status !== 'Bozza');
            shipmentPanel?.classList.toggle('d-none', status !== 'Confermato');
            paymentPanel?.classList.toggle('d-none', status !== 'Confermato');
            renderOrderItems();
            updateDelivery(status);
        }
        updateOrderDetailStatus(readOrderStatus(orderCode, order.status));
        confirmButton.addEventListener('click', () => {
            saveOrderStatus(orderCode, 'Confermato');
            order.status = 'Confermato';
            saveCurrentOrder();
            updateOrderDetailStatus('Confermato');
            showOrderToast('Ordine confermato.');
        });
        deliveryDateInput.addEventListener('change', () => {
            if (readOrderStatus(orderCode, order.status) !== 'Confermato' || !expectedDate) return;
            if (deliveryDateInput.value) saveActualDeliveryDate(orderCode, deliveryDateInput.value);
            else sessionStorage.removeItem(deliveryDateStorageKey(orderCode));
            updateDelivery('Confermato');
        });
        shipmentForm?.addEventListener('submit', (event) => {
            event.preventDefault();
            const data = new FormData(shipmentForm);
            order.shipment = {
                street: data.get('street'),
                street_number: data.get('street_number'),
                postal_code: data.get('postal_code'),
                city: data.get('city'),
            };
            expectedDate = data.get('expected_date');
            order.expectedDate = expectedDate;
            order.delivery = 'Pianificata';
            sessionStorage.setItem(expectedDeliveryDateStorageKey(orderCode), expectedDate);
            saveCurrentOrder();
            updateDelivery(currentStatus);
            shipmentPanel.open = false;
            showOrderToast('Spedizione registrata.');
        });
        paymentForm?.addEventListener('submit', (event) => {
            event.preventDefault();
            const data = new FormData(paymentForm);
            const amount = Number(data.get('amount'));
            if (!Number.isFinite(amount) || amount <= 0) return;
            order.payments = Array.isArray(order.payments) ? order.payments : [];
            order.payments.push({ amount, method: data.get('method') });
            order.paid = getPaidAmount();
            saveCurrentOrder();
            updatePaymentSummary();
            paymentForm.reset();
            paymentPanel.open = false;
            showOrderToast('Pagamento registrato.');
        });
    }

    document.querySelector('[data-order-toast-dismiss]')?.addEventListener('click', () => document.querySelector('#order-demo-toast')?.classList.remove('show'));

    const articleActionLink = document.querySelector('[data-add-to-order]');
    const editingLineIndex = Number.parseInt(articleActionLink?.dataset.orderLineIndex || '', 10);
    const editingOrder = articleActionLink ? getDemoOrder(articleActionLink.dataset.orderCode) : null;
    const lineBeingEdited = Number.isInteger(editingLineIndex) && editingOrder
        ? editingOrder.items[editingLineIndex]
        : null;
    const articlePrice = document.querySelector('#article-price');
    if (articlePrice) {
        const currentColor = document.querySelector('#article-current-color');
        const surchargeTotal = document.querySelector('#article-surcharge-total');
        const articleSlug = document.querySelector('.article-layout')?.dataset.articleSlug;
        const article = demoArticles[articleSlug];
        const inventory = document.querySelector('#article-current-inventory');
        if (inventory && article) inventory.textContent = `${article.stock} pz`;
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

        if (lineBeingEdited) {
            const colorChoices = [...document.querySelectorAll('.article-color-choice')];
            const savedColor = lineBeingEdited.selectedColor || String(lineBeingEdited.options || '')
                .split(' · ').find((value) => colorChoices.some((choice) => choice.value === value));
            const colorChoice = colorChoices.find((choice) => choice.value === savedColor);
            if (colorChoice) colorChoice.checked = true;

            const finish = document.querySelector('#article-finish');
            const finishChoices = [...(finish?.options || [])];
            const savedFinish = lineBeingEdited.finishValue || String(lineBeingEdited.options || '')
                .split(' · ').map((value) => finishChoices.find((option) => option.dataset.articleOptionValue === value)?.value)
                .find(Boolean);
            if (finish && savedFinish) finish.value = savedFinish;

            document.querySelectorAll('#article-extra-options select').forEach((select, index) => {
                if (lineBeingEdited.extraOptions?.[index]) select.value = lineBeingEdited.extraOptions[index];
            });
            const quantity = document.querySelector('#article-quantity');
            if (quantity) quantity.value = lineBeingEdited.quantity || 1;
        }

        document.querySelectorAll('.article-color-choice').forEach((choice) => choice.addEventListener('change', updateArticleConfiguration));
        document.querySelector('#article-finish')?.addEventListener('change', updateArticleConfiguration);
        updateArticleConfiguration();
    }

    articleActionLink?.addEventListener('click', (event) => {
        event.preventDefault();
        const link = event.currentTarget;
        const orderCode = link.dataset.orderCode;
        const order = getDemoOrder(orderCode);
        if (!order || readOrderStatus(orderCode, order.status) !== 'Bozza') return;
        const selectedOptions = [];
        const selectedColorChoice = document.querySelector('.article-color-choice:checked');
        const selectedColor = selectedColorChoice?.value || '';
        if (selectedColor) selectedOptions.push(selectedColor);
        const finish = document.querySelector('#article-finish');
        const finishValue = finish?.value || 'standard';
        if (finish?.value) {
            const selectedFinish = finish.selectedOptions[0];
            selectedOptions.push(selectedFinish.dataset.articleOptionValue || selectedFinish.textContent.split(' · ')[0]);
        }
        const extraOptions = [...document.querySelectorAll('#article-extra-options select')]
            .map((select) => select.value).filter(Boolean);
        extraOptions.forEach((value) => selectedOptions.push(value));
        const articleSlug = link.dataset.articleSlug;
        const article = demoArticles[articleSlug] || demoArticles['divano-nuvola'];
        const changedLine = {
            slug: articleSlug,
            name: 'Nome Prodotto',
            options: selectedOptions.join(' · ') || 'Standard',
            quantity: Math.max(1, Number.parseInt(document.querySelector('#article-quantity')?.value || '1', 10)),
            unitPrice: 0,
            stock: lineBeingEdited?.stock ?? article.stock,
            selectedColor,
            finishValue,
            extraOptions,
            isCustomized: Boolean(
                (selectedColorChoice && selectedColorChoice.id !== 'color-current')
                || finishValue !== 'standard'
                || extraOptions.length
            ),
        };
        if (lineBeingEdited && order.items[editingLineIndex]) {
            order.items[editingLineIndex] = { ...lineBeingEdited, ...changedLine };
        } else {
            order.items.push(changedLine);
        }
        saveDemoOrder(orderCode, order);
        window.location.href = `/mockups/ordini/${encodeURIComponent(orderCode)}/`;
    });
})();
