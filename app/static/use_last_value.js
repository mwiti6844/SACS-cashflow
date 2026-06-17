// The only JS in the build (techstack.md). Two jobs:
//  1. "Use last value" copies the suggested prior-quarter value into the input.
//  2. Keep "Finalize & Generate PDF" disabled until both balances have a value,
//     enforcing the "impossible to generate with missing data" rule (frontend.md).
(function () {
  "use strict";

  var form = document.getElementById("report-form");
  if (!form) return;

  var finalizeBtn = document.getElementById("finalize-btn");
  var reserve = document.getElementById("private_reserve_balance");
  var investment = document.getElementById("investment_balance");

  function hasValue(input) {
    return input && input.value.trim() !== "";
  }

  function refreshFinalizeState() {
    finalizeBtn.disabled = !(hasValue(reserve) && hasValue(investment));
  }

  // "Use last value" buttons copy their target's data-last into the input.
  var buttons = document.querySelectorAll(".use-last");
  Array.prototype.forEach.call(buttons, function (btn) {
    btn.addEventListener("click", function () {
      var input = document.getElementById(btn.getAttribute("data-target"));
      if (input && input.dataset.last) {
        input.value = input.dataset.last;
        refreshFinalizeState();
        input.focus();
      }
    });
  });

  [reserve, investment].forEach(function (input) {
    if (input) input.addEventListener("input", refreshFinalizeState);
  });

  refreshFinalizeState();
})();
