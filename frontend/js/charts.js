/**
 * NeedWise - Enterprise Chart Visualizations
 */

let allocationChart = null;
let comparisonChart = null;
let analyticsPieChart = null;

function initCharts() {
  if (typeof Chart === 'undefined') return;

  Chart.defaults.color = '#94A3B8';
  Chart.defaults.font.family = "'Inter', sans-serif";

  // 1. Dashboard Doughnut Chart
  const allocCanvas = document.getElementById('allocationChart');
  if (allocCanvas) {
    allocationChart = new Chart(allocCanvas.getContext('2d'), {
      type: 'doughnut',
      data: {
        labels: [],
        datasets: [{
          data: [],
          backgroundColor: [],
          borderWidth: 2,
          borderColor: '#1E293B',
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '72%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              boxWidth: 10,
              boxHeight: 10,
              padding: 12,
              usePointStyle: true,
              pointStyle: 'circle'
            }
          },
          tooltip: {
            backgroundColor: '#0F172A',
            borderColor: '#334155',
            borderWidth: 1,
            padding: 12,
            callbacks: {
              label: function(context) {
                const val = context.raw || 0;
                return ` Allocated: ₹${val.toLocaleString('en-IN')}`;
              }
            }
          }
        }
      }
    });
  }

  // 2. Dashboard Spent vs Remaining Bar Chart
  const compCanvas = document.getElementById('comparisonChart');
  if (compCanvas) {
    comparisonChart = new Chart(compCanvas.getContext('2d'), {
      type: 'bar',
      data: {
        labels: [],
        datasets: [
          {
            label: 'Spent (₹)',
            data: [],
            backgroundColor: '#EF4444',
            borderRadius: 4
          },
          {
            label: 'Remaining (₹)',
            data: [],
            backgroundColor: '#10B981',
            borderRadius: 4
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            grid: { display: false },
            ticks: { font: { size: 11 } }
          },
          y: {
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            ticks: {
              callback: function(value) {
                return '₹' + (value >= 1000 ? (value / 1000) + 'k' : value);
              }
            }
          }
        },
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: {
              boxWidth: 10,
              boxHeight: 10,
              usePointStyle: true
            }
          },
          tooltip: {
            backgroundColor: '#0F172A',
            borderColor: '#334155',
            borderWidth: 1,
            padding: 10
          }
        }
      }
    });
  }

  // 3. Dedicated Analytics Section Full Pie Chart
  const analyticsCanvas = document.getElementById('analyticsFullPieChart');
  if (analyticsCanvas) {
    analyticsPieChart = new Chart(analyticsCanvas.getContext('2d'), {
      type: 'pie',
      data: {
        labels: [],
        datasets: [{
          data: [],
          backgroundColor: [],
          borderWidth: 2,
          borderColor: '#1E293B'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'right',
            labels: {
              boxWidth: 12,
              padding: 14,
              usePointStyle: true
            }
          }
        }
      }
    });
  }
}

function updateCharts(wallets) {
  if (!wallets || wallets.length === 0) return;

  const labels = wallets.map(w => w.name);
  const allocations = wallets.map(w => w.allocated_amount);
  const colors = wallets.map(w => w.color || '#10B981');
  const spentAmounts = wallets.map(w => w.spent_amount);
  const remainingAmounts = wallets.map(w => w.balance);

  // Update Doughnut
  if (allocationChart) {
    allocationChart.data.labels = labels;
    allocationChart.data.datasets[0].data = allocations;
    allocationChart.data.datasets[0].backgroundColor = colors;
    allocationChart.update();
  }

  // Update Comparison Bar Chart
  if (comparisonChart) {
    comparisonChart.data.labels = labels;
    comparisonChart.data.datasets[0].data = spentAmounts;
    comparisonChart.data.datasets[1].data = remainingAmounts;
    comparisonChart.update();
  }

  // Update Full Analytics Pie Chart
  if (analyticsPieChart) {
    analyticsPieChart.data.labels = labels;
    analyticsPieChart.data.datasets[0].data = allocations;
    analyticsPieChart.data.datasets[0].backgroundColor = colors;
    analyticsPieChart.update();
  }
}
