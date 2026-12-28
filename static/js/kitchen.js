// Kitchen Display: refresh every 5 seconds, run the timers, send button clicks, beep on new orders.
(function () {
    const page = document.getElementById('kds');
    const board = document.getElementById('board');
    const error = document.getElementById('error');
    const late = Number(page.dataset.late) * 60;
    let known = null;  // new order numbers already seen
    let audio = null;

    function timers() {
        const now = Math.floor(Date.now() / 1000);
        board.querySelectorAll('.ticket').forEach(ticket => {
            const s = Math.max(0, now - Number(ticket.dataset.since));
            ticket.querySelector('.ticket__timer').textContent =
                `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
            ticket.classList.toggle('ticket--late',
                ticket.dataset.status !== 'READY' && now - Number(ticket.dataset.created) > late);
        });
    }

    function beep() {
        if (!audio) return;
        const tone = audio.createOscillator();
        tone.frequency.value = 880;
        tone.connect(audio.destination);
        tone.start();
        tone.stop(audio.currentTime + 0.4);
    }

    async function refresh(force) {
        try {
            const response = await fetch(page.dataset.url);
            if (!response.ok || response.redirected) return;
            const data = await response.json();
            if (known && data.new.some(n => !known.has(n))) beep();
            known = new Set(data.new);
            // do not wipe a reject reason that is being typed
            if (force || !board.querySelector('details[open]')) board.innerHTML = data.html;
            timers();
        } catch (problem) {
            // no connection: try again in 5 seconds
        }
    }

    board.addEventListener('submit', async event => {
        event.preventDefault();
        const form = event.target;
        form.querySelector('button').disabled = true;
        error.hidden = true;
        try {
            const response = await fetch(form.getAttribute('action'), {method: 'POST', body: new FormData(form)});
            if (!response.ok) {
                const data = await response.json().catch(() => ({}));
                error.textContent = data.error || 'That did not work. Reload the page.';
                error.hidden = false;
            }
        } catch (problem) {
            error.textContent = 'No connection. Try again.';
            error.hidden = false;
        }
        refresh(true);
    });

    document.getElementById('sound').addEventListener('click', event => {
        audio = audio || new AudioContext();  // browsers allow sound only after a click
        event.currentTarget.textContent = 'Sound is on';
        beep();
    });

    refresh(false);
    setInterval(() => refresh(false), 5000);
    setInterval(timers, 1000);
})();