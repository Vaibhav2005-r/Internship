document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('search-form');
  const resultsContainer = document.getElementById('search-results');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (resultsContainer) {
      resultsContainer.innerHTML = '<div class="text-center py-4"><div class="spinner-border" role="status"><span class="visually-hidden">Loading...</span></div></div>';
    }

    const payload = new URLSearchParams(new FormData(form)).toString();
    try {
      const response = await fetch(`/api/trains/search?${payload}`);
      const data = await response.json();
      
      if (!data || data.length === 0) {
        if (resultsContainer) {
          resultsContainer.innerHTML = '<div class="alert alert-warning text-center">No trains available for the selected route and date.</div>';
        }
        return;
      }
      
      let html = '<div class="table-responsive"><table class="table table-hover align-middle"><thead><tr><th>Train</th><th>Departure</th><th>Class</th><th>Seats</th><th>Fare</th><th>Action</th></tr></thead><tbody>';
      
      data.forEach(r => {
        const fare = parseFloat(r.fare).toFixed(2);
        html += `
          <tr>
            <td><strong>${r.train_number}</strong><br><small>${r.train_name}</small></td>
            <td>${r.departure_date} ${r.departure_time}</td>
            <td>${r.class_name}</td>
            <td><span class="badge ${r.available_seats > 0 ? 'bg-success' : 'bg-warning'}">${r.available_seats} Available</span></td>
            <td>₹${fare}</td>
            <td>
              <a href="/trains/${r.schedule_id}/seats?class_id=${r.class_id}&source_stop_id=${r.source_stop_id}&dest_stop_id=${r.dest_stop_id}" class="btn btn-sm btn-primary">Book</a>
            </td>
          </tr>
        `;
      });
      html += '</tbody></table></div>';
      
      if (resultsContainer) {
        resultsContainer.innerHTML = html;
      }
    } catch (err) {
      console.error(err);
      if (resultsContainer) {
        resultsContainer.innerHTML = '<div class="alert alert-danger text-center">Failed to fetch search results.</div>';
      }
    }
  });
});
