// Show only the fields that fit the order type, and block tables that are too small.
(function () {
    const form = document.getElementById('checkout');
    const type = form.elements.order_type;
    const pax = form.elements.pax;

    function refresh() {
        form.querySelectorAll('[data-show]').forEach(box => {
            const show = box.dataset.show === type.value;
            box.hidden = !show;
            const address = box.querySelector('[name=address]');
            if (address) address.disabled = !show;  // a disabled box is not sent
        });
        form.querySelectorAll('input[name=table]').forEach(input => {
            const small = Number(input.dataset.seats) < Number(pax.value || 1);
            input.disabled = input.hasAttribute('data-taken') || small;
            if (input.disabled) input.checked = false;
            input.parentElement.classList.toggle('seat--small', small);
        });
    }

    type.addEventListener('change', refresh);
    pax.addEventListener('input', refresh);
    refresh();
})();