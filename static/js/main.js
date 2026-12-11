// Smart Community JavaScript Enhancements

document.addEventListener('DOMContentLoaded', function() {
    // Sidebar toggle for mobile devices
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.app-sidebar');
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('show');
        });
    }

    // Auto dismiss flash messages after 6 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 6000);
    });

    // Image preview on file selection
    const imageInput = document.getElementById('id_image');
    const previewContainer = document.getElementById('imagePreviewContainer');
    const previewImg = document.getElementById('imagePreview');
    if (imageInput && previewContainer && previewImg) {
        imageInput.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                if (file.size > 5 * 1024 * 1024) {
                    alert('File size exceeds 5MB limit. Please choose a smaller image.');
                    imageInput.value = '';
                    previewContainer.classList.add('d-none');
                    return;
                }
                const reader = new FileReader();
                reader.onload = function(evt) {
                    previewImg.src = evt.target.result;
                    previewContainer.classList.remove('d-none');
                };
                reader.readAsDataURL(file);
            } else {
                previewContainer.classList.add('d-none');
            }
        });
    }

    // Interactive Priority Card selection logic in submit request
    const priorityRadios = document.querySelectorAll('input[name="reported_priority"]');
    function updatePriorityCards() {
        document.querySelectorAll('.priority-option-card').forEach(card => {
            card.classList.remove('selected-urgent', 'selected-high', 'selected-medium', 'selected-low');
        });
        priorityRadios.forEach(radio => {
            if (radio.checked) {
                const card = radio.closest('.priority-option-card');
                if (card) {
                    const val = radio.value.toLowerCase();
                    card.classList.add('selected-' + val);
                }
            }
        });
    }
    if (priorityRadios.length > 0) {
        priorityRadios.forEach(radio => {
            radio.addEventListener('change', updatePriorityCards);
        });
        updatePriorityCards();
    }
});
