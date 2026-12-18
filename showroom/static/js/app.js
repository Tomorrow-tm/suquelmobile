(() => {
    document.querySelectorAll('[data-auto-submit-switch] input[type="checkbox"]').forEach((input) => {
        input.addEventListener('change', () => input.form?.requestSubmit());
    });

    document.addEventListener('toggle', (event) => {
        const openedPanel = event.target;
        if (!(openedPanel instanceof HTMLDetailsElement)
            || !openedPanel.matches('details.add-panel[open]')) return;

        document.querySelectorAll('details.add-panel[open]').forEach((panel) => {
            if (panel !== openedPanel) panel.open = false;
        });
    }, true);

    const colorValues = {
        bianco: '#f8f9fa', avorio: '#f2ead8', crema: '#f1e4c8', beige: '#c8b99e',
        giallo: '#e5c54a', ocra: '#c49a3a', arancione: '#e98535', terracotta: '#b25e47',
        rosso: '#c84949', 'rosso mattone': '#a64b3c', rosa: '#d8879b', viola: '#8064a2',
        blu: '#4778a8', 'blu notte': '#39485a', azzurro: '#6ca6c8', verde: '#6f936c',
        'verde salvia': '#87927b', marrone: '#765540', 'noce chiaro': '#9c7658',
        nero: '#343434', 'nero opaco': '#343434', grigio: '#999b9e', 'grigio perla': '#c9cbd0',
    };
    const colorFamilies = [
        ['rosso', '#c84949'], ['rosa', '#d8879b'], ['arancione', '#e98535'],
        ['giallo', '#e5c54a'], ['verde', '#6f936c'], ['blu', '#4778a8'],
        ['azzurro', '#6ca6c8'], ['viola', '#8064a2'], ['marrone', '#765540'],
        ['noce', '#9c7658'], ['grigio', '#999b9e'], ['nero', '#343434'],
        ['bianco', '#f8f9fa'], ['avorio', '#f2ead8'], ['crema', '#f1e4c8'],
    ];

    document.querySelectorAll('[data-option-swatch]').forEach((swatch) => {
        const value = swatch.dataset.optionSwatch.trim().toLocaleLowerCase('it');
        const color = /^#[\da-f]{3,8}$/i.test(value)
            ? value
            : colorValues[value] || colorFamilies.find(([family]) => value.includes(family))?.[1];
        if (color) swatch.style.backgroundColor = color;
        else swatch.classList.add('bg-body-secondary');
    });

    document.querySelectorAll('[data-order-line-form]').forEach((selectionPanel) => {
        const controls = [...selectionPanel.querySelectorAll('[data-option-choice]')];
        const decimalFormat = new Intl.NumberFormat('it-IT', {
            minimumFractionDigits: 2, maximumFractionDigits: 2,
        });
        const parseAmount = (value) => {
            const parsed = Number(String(value ?? '').trim().replace(',', '.'));
            return Number.isFinite(parsed) ? parsed : 0;
        };
        const priceFields = [
            document.querySelector('#order-line-unit-price'),
            selectionPanel.querySelector('#order-line-unit-price-summary'),
        ].filter(Boolean);

        function updateSpec(groupKey) {
            const spec = document.querySelector(`[data-spec-characteristic="${CSS.escape(groupKey)}"]`);
            if (!spec) return;
            const selected = controls.find(
                (control) => control.dataset.optionGroup === groupKey && control.checked
            );
            spec.textContent = selected ? selected.dataset.optionValue : spec.dataset.specDefault;
        }

        function updatePrice() {
            const surcharge = controls
                .filter((control) => control.checked)
                .reduce((sum, control) => sum + parseAmount(control.dataset.optionSurcharge), 0);
            const price = decimalFormat.format(parseAmount(selectionPanel.dataset.basePrice) + surcharge);
            priceFields.forEach((field) => { field.textContent = price; });
        }

        controls.forEach((control) => control.addEventListener('change', () => {
            if (control.checked) {
                controls.forEach((other) => {
                    if (other !== control && other.dataset.optionGroup === control.dataset.optionGroup) {
                        other.checked = false;
                    }
                });
            }
            updateSpec(control.dataset.optionGroup);
            updatePrice();
        }));

        [...new Set(controls.map((control) => control.dataset.optionGroup))].forEach(updateSpec);
        updatePrice();
    });

    document.querySelectorAll('[data-customer-form]').forEach((form) => {
        const typeSelect = form.querySelector('[data-customer-type]');
        const privateFields = form.querySelector('[data-customer-fields="private"]');
        const companyFields = form.querySelector('[data-customer-fields="company"]');

        function setFieldsVisible(container, visible) {
            container.hidden = !visible;
            container.querySelectorAll('input').forEach((input) => {
                input.disabled = !visible;
                if (!visible) input.value = '';
            });
        }

        function updateCustomerFields() {
            const isCompany = typeSelect.value === 'COMPANY';
            setFieldsVisible(privateFields, !isCompany);
            setFieldsVisible(companyFields, isCompany);
        }

        typeSelect.addEventListener('change', updateCustomerFields);
        updateCustomerFields();
    });
})();
