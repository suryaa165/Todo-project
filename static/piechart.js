// Pie chart rendering for dashboard
function renderPieChart(progress, canvasId) {
    var ctx = document.getElementById(canvasId).getContext('2d');
    new Chart(ctx, {
        type: 'pie',
        data: {
            labels: ['Completed', 'Remaining'],
            datasets: [{
                data: [progress, 100 - progress],
                backgroundColor: ['#4caf50', '#e0e0e0']
            }]
        },
        options: {
            responsive: false,
            plugins: {
                legend: { display: true }
            }
        }
    });
}
