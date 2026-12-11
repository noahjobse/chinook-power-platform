// Minimal click-navigation for the static prototype.
// Each screen is a static frame; these handlers just move to the next frame on
// click (no state simulation). Transient states (02 typing, 05 sending) are
// reached via the footer navigation.
document.addEventListener('DOMContentLoaded', () => {
  const nav = {
    'review-button': '04-confirm.html',   // 03 compose -> confirm
    'confirm-send':  '05-sending.html',   // 04 confirm  -> sending
    'retry-button':  '07-sent.html',      // 06 error    -> (fixed) sent
    'recall-button': '08-recalled.html',  // 07 sent     -> recalled
  };
  for (const [id, href] of Object.entries(nav)) {
    const el = document.getElementById(id);
    if (el) {
      el.addEventListener('click', (e) => {
        e.preventDefault();          // stop the form submit / default action
        window.location.href = href;
      });
    }
  }
});
