/* cart.js — quantity stepper for the cart page */

function stepQty(button, delta) {
    const form = button.closest(".qty-form");
    const input = form.querySelector('input[name="quantity"]');
    const min = parseInt(input.min || "1", 10);
    const max = parseInt(input.max || "9999", 10);
    let value = parseInt(input.value || "1", 10) + delta;
    value = Math.max(min, Math.min(max, value));
    input.value = value;
}
