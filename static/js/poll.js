// Ask for the order status every 5 seconds and update the page without reloading.
(function () {
    const box = document.getElementById('track');
    const over = ['SERVED', 'CLOSED', 'REJECTED', 'CANCELLED'];
    let timer = null;

    function draw(data) {
        data.steps.forEach(step => {
            const item = box.querySelector(`[data-step="${step.key}"]`);
            item.classList.toggle('done', step.done);
            item.classList.toggle('current', step.current);
            item.querySelector('small').textContent = step.time || '–';
        });
        const eta = document.getElementById('eta');
        eta.hidden = !data.eta;
        eta.querySelector('strong').textContent = data.eta;
        const stopped = document.getElementById('stopped');
        stopped.hidden = data.status !== 'REJECTED' && data.status !== 'CANCELLED';
        stopped.textContent = `Order ${data.label.toLowerCase()}. ${data.reason}`;
        const cancel = document.getElementById('cancel');
        if (cancel && data.status !== 'RECEIVED') cancel.remove();
    }

    async function check() {
        try {
            const response = await fetch(box.dataset.url);
            if (response.ok) {
                const data = await response.json();
                draw(data);
                if (over.includes(data.status)) clearInterval(timer);
            }
        } catch (error) {
            // no connection: try again in 5 seconds
        }
    }

    if (!over.includes(box.dataset.status)) timer = setInterval(check, 5000);
})();