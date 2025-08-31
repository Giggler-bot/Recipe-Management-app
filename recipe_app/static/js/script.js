  document.addEventListener('DOMContentLoaded', function() {
    const container = document.getElementById('ingredients-container');
    const addButton = document.getElementById('add-ingredient');
    
    addButton.addEventListener('click', function() {
        const newRow = document.createElement('div');
        newRow.className = 'ingredient-row row mb-2';
        newRow.innerHTML = `
            <div class="col-md-6">
                <input type="text" class="form-control" name="ingredient_name[]" placeholder="Ingredient name">
            </div>
            <div class="col-md-4">
                <input type="text" class="form-control" name="ingredient_quantity[]" placeholder="Quantity (e.g., 2 cups)">
            </div>
            <div class="col-md-2">
                <button type="button" class="btn btn-outline-danger remove-ingredient">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        `;
        container.appendChild(newRow);
        updateRemoveButtons();
        
        // Scroll the new ingredient into view
        newRow.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

        const favoriteBtn = document.getElementById('favorite-btn');
        if (!favoriteBtn) return;
        favoriteBtn.addEventListener('click', async function () {
        const pk = window.RECIPE_PK;
        if (!pk) return;
        const csrftoken = getCookie('csrftoken');
        try {
        const res = await fetch(`/recipes/${pk}/favorite/`, { method: 'POST', headers: {'X-CSRFToken': csrftoken}, credentials: 'same-origin' });
        if (res.ok) {
            // Toggle UI — simple approach is reload
            window.location.reload();
        } else {
            const data = await res.json();
            alert(data.message || 'Could not toggle favorite');
        }
        } catch (err) {
        console.error(err);
        }
        });
    
    container.addEventListener('click', function(e) {
        if (e.target.closest('.remove-ingredient')) {
            e.target.closest('.ingredient-row').remove();
            updateRemoveButtons();
        }
    });
    
    function updateRemoveButtons() {
        const rows = container.querySelectorAll('.ingredient-row');
        rows.forEach((row, index) => {
            const removeBtn = row.querySelector('.remove-ingredient');
            removeBtn.disabled = rows.length === 1;
        });
    }
    
    // Form submission handler (demo)
    document.getElementById('recipeForm').addEventListener('submit', function(e) {
        e.preventDefault();
        alert('Recipe would be saved! (This is a demo)');
    });

});
});