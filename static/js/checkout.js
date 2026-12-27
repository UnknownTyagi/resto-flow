// Show only the fields that fit the order type, and help choose enough seats.
(function () {
    const form = document.getElementById('checkout');
    const type = form.elements.order_type;
    const pax = form.elements.pax;
    const boxes = [...form.querySelectorAll('input[name=tables]')];
    const note = document.getElementById('seats');

    const people = () => Number(pax.value || 1);
    const seats = () => boxes.filter(b => b.checked).reduce((sum, b) => sum + Number(b.dataset.seats), 0);

    function count() {
        const have = seats();
        note.textContent = have < people()
            ? `Seats chosen: ${have} of ${people()}. Choose ${people() - have} more.`
            : `Seats chosen: ${have} for ${people()} people.`;
    }

    // drop earlier tables that are no longer needed, so one click can switch tables
    function trim(latest) {
        boxes.forEach(box => {
            const own = box.closest('.seat--mine');
            if (box !== latest && box.checked && !own && seats() - Number(box.dataset.seats) >= people()) {
                box.checked = false;
            }
        });
    }

    function refresh() {
        form.querySelectorAll('[data-show]').forEach(box => {
            const show = box.dataset.show === type.value;
            box.hidden = !show;
            const address = box.querySelector('[name=address]');
            if (address) address.disabled = !show;  // a disabled box is not sent
        });
        count();
    }

    boxes.forEach(box => box.addEventListener('change', () => {
        if (box.checked) trim(box);
        count();
    }));
    type.addEventListener('change', refresh);
    pax.addEventListener('input', refresh);
    refresh();
})();