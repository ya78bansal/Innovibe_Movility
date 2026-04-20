/**
 * InnoVibe EVCare Dashboard JavaScript
 * Handles sidebar, modals, tables, and API interactions
 */

// ========================================
// SIDEBAR FUNCTIONS
// ========================================
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  sidebar.classList.toggle('collapsed');
  
  // Update toggle button icon
  const toggle = document.getElementById('sidebarToggle');
  const icon = toggle.querySelector('i');
  if (sidebar.classList.contains('collapsed')) {
    icon.classList.remove('fa-chevron-left');
    icon.classList.add('fa-chevron-right');
  } else {
    icon.classList.remove('fa-chevron-right');
    icon.classList.add('fa-chevron-left');
  }
  
  // Save state
  localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
}

function openMobileSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  sidebar.classList.add('mobile-open');
  overlay.classList.add('show');
}

function closeMobileSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  sidebar.classList.remove('mobile-open');
  overlay.classList.remove('show');
}

// ========================================
// THEME FUNCTIONS
// ========================================
function toggleTheme() {
  const html = document.documentElement;
  const icon = document.getElementById('themeIcon');
  const current = html.getAttribute('data-theme') || 'dark';
  const next = current === 'dark' ? 'light' : 'dark';
  
  html.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  
  if (icon) {
    if (next === 'dark') {
      icon.classList.remove('fa-sun');
      icon.classList.add('fa-moon');
    } else {
      icon.classList.remove('fa-moon');
      icon.classList.add('fa-sun');
    }
  }
}

// ========================================
// PDF DIAGNOSTIC FUNCTIONS
// ========================================
let currentServiceId = '';

function searchReport() {
  const val = document.getElementById('serviceId').value.trim();
  if (!val) {
    showToast('Please enter Service ID', 'error');
    return;
  }
  
  currentServiceId = val;
  
  // Show status badge
  const badge = document.getElementById('statusBadge');
  const statusText = document.getElementById('statusText');
  if (badge && statusText) {
    badge.classList.remove('hidden');
    statusText.textContent = 'Loaded: ' + val;
  }
  
  // Show PDF preview
  const frame = document.getElementById('pdfFrame');
  const emptyPreview = document.getElementById('emptyPreview');
  if (frame && emptyPreview) {
    frame.src = `/api/preview-pdf/${currentServiceId}`;
    frame.style.display = 'block';
    emptyPreview.style.display = 'none';
  }
  
  showToast('Service ID loaded', 'success');
}

function viewPdf() {
  if (!currentServiceId) {
    showToast('Please search a Service ID first', 'error');
    return;
  }
  window.open(`/api/preview-pdf/${currentServiceId}`, '_blank');
}

function downloadPdf() {
  if (!currentServiceId) {
    showToast('Please search a Service ID first', 'error');
    return;
  }
  window.location.href = `/api/download-pdf/${currentServiceId}`;
}

function sendWhatsapp() {
  if (!currentServiceId) {
    showToast('Please search a Service ID first', 'error');
    return;
  }
  
  showToast('Sending WhatsApp...', 'info');
  
  fetch(`/api/send-whatsapp/${currentServiceId}`, { method: 'POST' })
    .then(r => r.json())
    .then(d => {
      showToast('WhatsApp sent successfully!', 'success');
    })
    .catch(e => {
      showToast('Error sending WhatsApp', 'error');
    });
}

// ========================================
// ACTION MENU FUNCTIONS
// ========================================
function toggleActionMenu(btn) {
  // Close all other open menus
  document.querySelectorAll('.action-menu.show').forEach(menu => {
    if (menu !== btn.nextElementSibling) {
      menu.classList.remove('show');
    }
  });
  
  // Toggle current menu
  const menu = btn.nextElementSibling;
  menu.classList.toggle('show');
  
  // Position menu to stay within viewport
  const rect = menu.getBoundingClientRect();
  if (rect.bottom > window.innerHeight) {
    menu.style.top = 'auto';
    menu.style.bottom = '100%';
    menu.style.marginTop = '0';
    menu.style.marginBottom = '4px';
  }
}

// Close action menus when clicking outside
document.addEventListener('click', function(e) {
  if (!e.target.closest('.action-dropdown')) {
    document.querySelectorAll('.action-menu.show').forEach(menu => {
      menu.classList.remove('show');
    });
  }
});

// ========================================
// BOOKING ACTION FUNCTIONS
// ========================================
function viewBookingDetails(bookingId) {
  showToast(`Viewing details for ${bookingId}`, 'info');
}

function previewPdf(bookingId) {
  window.open(`/api/preview-pdf/${bookingId}`, '_blank');
}

function acceptBooking(bookingId) {
  fetch(`/dashboard/api/bookings/${bookingId}/accept`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  })
    .then(r => r.json())
    .then(d => {
      showToast('Booking accepted successfully', 'success');
      setTimeout(() => location.reload(), 1000);
    })
    .catch(e => {
      showToast('Error accepting booking', 'error');
    });
}

function rejectBooking(bookingId) {
  fetch(`/dashboard/api/bookings/${bookingId}/reject`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  })
    .then(r => r.json())
    .then(d => {
      showToast('Booking rejected', 'success');
      setTimeout(() => location.reload(), 1000);
    })
    .catch(e => {
      showToast('Error rejecting booking', 'error');
    });
}

// Vendor-specific booking actions
function vendorAcceptBooking(bookingId) {
  fetch(`/vendor/dashboard/api/bookings/${bookingId}/accept`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  })
    .then(r => r.json())
    .then(d => {
      showToast('Booking accepted successfully', 'success');
      setTimeout(() => location.reload(), 1000);
    })
    .catch(e => {
      showToast('Error accepting booking', 'error');
    });
}

function vendorRejectBooking(bookingId) {
  fetch(`/vendor/dashboard/api/bookings/${bookingId}/reject`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  })
    .then(r => r.json())
    .then(d => {
      showToast('Booking rejected', 'success');
      setTimeout(() => location.reload(), 1000);
    })
    .catch(e => {
      showToast('Error rejecting booking', 'error');
    });
}

// ========================================
// ASSIGN TECHNICIAN MODAL
// ========================================
function openAssignModal(bookingId) {
  const modal = document.getElementById('assignTechModal');
  const bookingIdInput = document.getElementById('assignBookingId');
  if (bookingIdInput) {
    bookingIdInput.value = bookingId;
  }
  if (modal) {
    modal.classList.add('show');
  }
}

function closeAssignModal() {
  const modal = document.getElementById('assignTechModal');
  if (modal) {
    modal.classList.remove('show');
  }
}

function confirmAssignTech() {
  const bookingId = document.getElementById('assignBookingId').value;
  const techSelect = document.getElementById('assignTechSelect');
  const techName = techSelect ? techSelect.value : '';
  
  if (!techName) {
    showToast('Please select a technician', 'error');
    return;
  }
  
  const isVendor = window.location.pathname.includes('/vendor/');
  const endpoint = isVendor 
    ? `/vendor/dashboard/api/bookings/${bookingId}/assign-technician`
    : `/dashboard/api/bookings/${bookingId}/assign-technician`;
  
  fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ technician_name: techName })
  })
    .then(r => r.json())
    .then(d => {
      showToast(`Technician ${techName} assigned successfully`, 'success');
      closeAssignModal();
      setTimeout(() => location.reload(), 1000);
    })
    .catch(e => {
      showToast('Error assigning technician', 'error');
    });
}

// ========================================
// TECHNICIAN MODAL FUNCTIONS
// ========================================
function openAddTechModal() {
  const modal = document.getElementById('addTechModal');
  if (modal) {
    modal.classList.add('show');
  }
}

function closeAddTechModal() {
  const modal = document.getElementById('addTechModal');
  if (modal) {
    modal.classList.remove('show');
  }
  
  // Reset form
  const form = document.getElementById('addTechForm');
  if (form) {
    form.reset();
  }
  
  // Reset photo preview
  const preview = document.getElementById('photoPreview');
  if (preview) {
    preview.innerHTML = '<i class="fas fa-user"></i>';
  }
}

function previewPhoto(input) {
  const preview = document.getElementById('photoPreview');
  if (input.files && input.files[0] && preview) {
    const reader = new FileReader();
    reader.onload = function(e) {
      preview.innerHTML = `<img src="${e.target.result}" alt="Preview" />`;
    };
    reader.readAsDataURL(input.files[0]);
  }
}

function saveTechnician(event) {
  event.preventDefault();
  
  const form = document.getElementById('addTechForm');
  const formData = new FormData(form);
  
  // Validate required fields
  const name = formData.get('name');
  const mobile = formData.get('mobile');
  
  if (!name || !mobile) {
    showToast('Please fill in all required fields', 'error');
    return;
  }
  
  const isVendor = window.location.pathname.includes('/vendor/');
  const endpoint = isVendor 
    ? '/vendor/dashboard/api/technicians'
    : '/dashboard/api/technicians';
  
  fetch(endpoint, {
    method: 'POST',
    body: formData
  })
    .then(r => r.json())
    .then(d => {
      if (d.success) {
        showToast('Technician created successfully', 'success');
        closeAddTechModal();
        setTimeout(() => location.reload(), 1000);
      } else {
        showToast(d.message || 'Error creating technician', 'error');
      }
    })
    .catch(e => {
      showToast('Error creating technician', 'error');
    });
}

// ========================================
// TECHNICIAN ACTIONS
// ========================================
function openEditTechModal(name, mobile, city, status) {
  document.getElementById('editTechOriginalName').value = name;
  document.getElementById('editTechName').value = name;
  document.getElementById('editTechMobile').value = mobile || '';
  document.getElementById('editTechCity').value = city || '';
  document.getElementById('editTechStatus').value = status || 'Active';
  document.getElementById('editTechModal').style.display = 'flex';
}

function closeEditTechModal() {
  document.getElementById('editTechModal').style.display = 'none';
}

function saveEditTechnician(event) {
  event.preventDefault();
  const originalName = document.getElementById('editTechOriginalName').value;
  const name = document.getElementById('editTechName').value;
  const mobile = document.getElementById('editTechMobile').value;
  const city = document.getElementById('editTechCity').value;
  const status = document.getElementById('editTechStatus').value;

  if (!name || !mobile) {
    showToast('Name and Mobile are required', 'error');
    return;
  }

  const isVendor = window.location.pathname.includes('/vendor/');
  const endpoint = isVendor
    ? `/vendor/dashboard/api/technicians/${originalName}/update`
    : `/dashboard/api/technicians/${originalName}/update`;

  const formData = new FormData();
  formData.append('mobile', mobile);
  formData.append('city', city);
  formData.append('status', status);

  fetch(endpoint, {
    method: 'POST',
    body: formData
  })
    .then(r => r.json())
    .then(d => {
      if (d.success) {
        showToast('Technician updated successfully', 'success');
        closeEditTechModal();
        setTimeout(() => location.reload(), 1000);
      } else {
        showToast('Failed to update technician', 'error');
      }
    })
    .catch(e => {
      showToast('Error updating technician', 'error');
    });
}

function editTech(name) {
  showToast(`Edit technician: ${name}`, 'info');
}

function toggleTechStatus(name, newStatus) {
  const isVendor = window.location.pathname.includes('/vendor/');
  const endpoint = isVendor 
    ? `/vendor/dashboard/api/technicians/${name}/update`
    : `/dashboard/api/technicians/${name}/update`;
  
  fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `status=${newStatus}`
  })
    .then(r => r.json())
    .then(d => {
      const actionText = newStatus === 'Active' ? 'activated' : 'deactivated';
      showToast(`Technician ${actionText}`, 'success');
      setTimeout(() => location.reload(), 1000);
    })
    .catch(e => {
      showToast('Error updating technician status', 'error');
    });
}

function deleteTech(name) {
  if (!confirm(`Are you sure you want to delete ${name}?`)) {
    return;
  }
  
  const isVendor = window.location.pathname.includes('/vendor/');
  const endpoint = isVendor 
    ? `/vendor/dashboard/api/technicians/${name}/delete`
    : `/dashboard/api/technicians/${name}/delete`;
  
  fetch(endpoint, {
    method: 'POST'
  })
    .then(r => r.json())
    .then(d => {
      showToast('Technician deleted', 'success');
      setTimeout(() => location.reload(), 1000);
    })
    .catch(e => {
      showToast('Error deleting technician', 'error');
    });
}

// ========================================
// SEARCH FUNCTIONS
// ========================================
function searchBookings() {
  const input = document.getElementById('bookingSearch');
  const filter = input ? input.value.toLowerCase() : '';
  const table = document.getElementById('bookingsTable');
  
  if (!table) return;
  
  const rows = table.getElementsByTagName('tbody')[0].getElementsByTagName('tr');
  
  for (let i = 0; i < rows.length; i++) {
    const cells = rows[i].getElementsByTagName('td');
    let match = false;
    
    for (let j = 0; j < cells.length; j++) {
      if (cells[j].textContent.toLowerCase().indexOf(filter) > -1) {
        match = true;
        break;
      }
    }
    
    rows[i].style.display = match ? '' : 'none';
  }
}

function searchTechnicians() {
  const input = document.getElementById('techSearch');
  const filter = input ? input.value.toLowerCase() : '';
  const table = document.getElementById('techniciansTable');
  
  if (!table) return;
  
  const rows = table.getElementsByTagName('tbody')[0].getElementsByTagName('tr');
  
  for (let i = 0; i < rows.length; i++) {
    const cells = rows[i].getElementsByTagName('td');
    let match = false;
    
    for (let j = 0; j < cells.length; j++) {
      if (cells[j].textContent.toLowerCase().indexOf(filter) > -1) {
        match = true;
        break;
      }
    }
    
    rows[i].style.display = match ? '' : 'none';
  }
}

function toggleColumnMenu() {
  // Placeholder for column toggle functionality
  showToast('Column toggle feature coming soon', 'info');
}

// ========================================
// TOAST NOTIFICATIONS
// ========================================
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  
  const iconMap = {
    success: 'fa-check-circle',
    error: 'fa-times-circle',
    info: 'fa-info-circle',
    warning: 'fa-exclamation-circle'
  };
  
  toast.innerHTML = `
    <i class="fas ${iconMap[type] || iconMap.info}"></i>
    <span>${message}</span>
  `;
  
  container.appendChild(toast);
  
  // Trigger animation
  setTimeout(() => toast.classList.add('show'), 10);
  
  // Remove after 3 seconds
  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// ========================================
// KEYBOARD SHORTCUTS
// ========================================
document.addEventListener('keydown', function(e) {
  // Ctrl/Cmd + S to focus search
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    e.preventDefault();
    const searchInput = document.getElementById('globalSearch');
    if (searchInput) {
      searchInput.focus();
    }
  }
  
  // Escape to close modals
  if (e.key === 'Escape') {
    closeAddTechModal();
    closeAssignModal();
    closeMobileSidebar();
  }
});

// ========================================
// INITIALIZATION
// ========================================
document.addEventListener('DOMContentLoaded', function() {
  // Restore sidebar state
  const sidebar = document.getElementById('sidebar');
  const sidebarCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
  if (sidebar && sidebarCollapsed) {
    sidebar.classList.add('collapsed');
    const icon = document.querySelector('#sidebarToggle i');
    if (icon) {
      icon.classList.remove('fa-chevron-left');
      icon.classList.add('fa-chevron-right');
    }
  }
  
  // Restore theme
  const savedTheme = localStorage.getItem('theme') || 'dark';
  document.documentElement.setAttribute('data-theme', savedTheme);
  const themeIcon = document.getElementById('themeIcon');
  if (themeIcon) {
    if (savedTheme === 'light') {
      themeIcon.classList.remove('fa-moon');
      themeIcon.classList.add('fa-sun');
    }
  }
});
