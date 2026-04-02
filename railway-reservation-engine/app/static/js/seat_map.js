document.addEventListener('DOMContentLoaded', async () => {
    const seatMapContainer = document.getElementById('seat-map-container');
    const hiddenSeatInputs = document.getElementById('hidden-seat-inputs');
    const scheduleId = seatMapContainer?.dataset.scheduleId;
    const classId = seatMapContainer?.dataset.classId;

    if (!seatMapContainer || !scheduleId || !classId) return;

    try {
        const response = await fetch(`/api/seats/${scheduleId}/${classId}`);
        const seats = await response.json();

        let html = '<div class="seat-grid">';
        seats.forEach(s => {
            let className = 'seat-btn ';
            if (s.seat_status === 'Available') className += 'btn btn-outline-success';
            else if (s.seat_status === 'Waitlist') className += 'btn btn-outline-warning';
            else className += 'btn btn-secondary disabled';

            html += `<button type="button" class="${className}" data-seat-id="${s.seat_id}" ${s.seat_status === 'Booked' ? 'disabled' : ''}>${s.seat_number}</button>`;
        });
        html += '</div>';

        seatMapContainer.innerHTML = html;

        // selection logic
        const selectedIds = new Set();
        document.querySelectorAll('.seat-btn:not(.disabled)').forEach(btn => {
            btn.addEventListener('click', () => {
                const id = btn.dataset.seatId;
                if (selectedIds.has(id)) {
                    selectedIds.delete(id);
                    btn.classList.remove('active');
                } else {
                    selectedIds.add(id);
                    btn.classList.add('active');
                }
                
                hiddenSeatInputs.innerHTML = '';
                selectedIds.forEach(val => {
                    const inp = document.createElement('input');
                    inp.type = 'hidden';
                    inp.name = 'seat_ids';
                    inp.value = val;
                    hiddenSeatInputs.appendChild(inp);
                });
            });
        });

    } catch (err) {
        console.error(err);
        seatMapContainer.innerHTML = '<div class="alert alert-danger text-center">Failed to load seat map.</div>';
    }
});
