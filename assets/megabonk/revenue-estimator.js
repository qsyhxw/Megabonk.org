(function () {
  "use strict";

  function computeSteamPayout(copiesMillions, avgPriceUsd, deductionPct) {
    var copies = Math.max(0.1, Number(copiesMillions) || 0);
    var price = Math.max(0.5, Number(avgPriceUsd) || 0);
    var dedRate = Math.min(0.4, Math.max(0, (Number(deductionPct) || 0) / 100));

    var grossM = copies * price;
    var deductionM = grossM * dedRate;
    var adjustedM = grossM - deductionM;

    var tier1Base = Math.min(adjustedM, 10);
    var tier2Base = Math.min(Math.max(adjustedM - 10, 0), 40);
    var tier3Base = Math.max(adjustedM - 50, 0);

    var tier1Cut = tier1Base * 0.30;
    var tier2Cut = tier2Base * 0.25;
    var tier3Cut = tier3Base * 0.20;

    var totalValveCutM = tier1Cut + tier2Cut + tier3Cut;
    var preTaxPayoutM = adjustedM - totalValveCutM;
    var effectiveValvePct = adjustedM > 0 ? (totalValveCutM / adjustedM) * 100 : 0;

    return {
      grossM: grossM,
      deductionM: deductionM,
      adjustedM: adjustedM,
      tier1Cut: tier1Cut,
      tier2Cut: tier2Cut,
      tier3Cut: tier3Cut,
      totalValveCutM: totalValveCutM,
      preTaxPayoutM: preTaxPayoutM,
      effectiveValvePct: effectiveValvePct
    };
  }

  function fmtM(val) {
    return "$" + val.toFixed(2) + "M";
  }

  function initEstimator() {
    var root = document.getElementById("rev-estimator");
    if (!root) return;

    var copiesInput = document.getElementById("est-copies");
    var priceInput = document.getElementById("est-price");
    var dedInput = document.getElementById("est-deduction");

    var copiesVal = document.getElementById("est-copies-val");
    var priceVal = document.getElementById("est-price-val");
    var dedVal = document.getElementById("est-deduction-val");

    var outGross = document.getElementById("out-gross");
    var outAdjusted = document.getElementById("out-adjusted");
    var outValve = document.getElementById("out-valve");
    var outValveDetail = document.getElementById("out-valve-detail");
    var outPayout = document.getElementById("out-payout");
    var outStatus = document.getElementById("out-status");

    function render() {
      var copies = parseFloat(copiesInput.value);
      var price = parseFloat(priceInput.value);
      var ded = parseFloat(dedInput.value);

      copiesVal.textContent = copies.toFixed(1) + "M copies";
      priceVal.textContent = "$" + price.toFixed(2);
      dedVal.textContent = ded.toFixed(0) + "%";

      var res = computeSteamPayout(copies, price, ded);
      outGross.textContent = fmtM(res.grossM);
      outAdjusted.textContent = fmtM(res.adjustedM);
      outValve.textContent = fmtM(res.totalValveCutM) + " (" + res.effectiveValvePct.toFixed(1) + "%)";
      outValveDetail.textContent =
        "Tier 1 (30% on first $10M): " + fmtM(res.tier1Cut) +
        " · Tier 2 (25% on $10M-$50M): " + fmtM(res.tier2Cut) +
        (res.tier3Cut > 0 ? " · Tier 3 (20% above $50M): " + fmtM(res.tier3Cut) : "");
      outPayout.textContent = fmtM(res.preTaxPayoutM);
      outStatus.textContent =
        "Modeled from " + copies.toFixed(1) + "M copies at $" + price.toFixed(2) +
        " average price with " + ded.toFixed(0) + "% refund/VAT deduction. Pre-tax estimate only.";
    }

    var presets = root.querySelectorAll("[data-preset]");
    for (var i = 0; i < presets.length; i++) {
      presets[i].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        copiesInput.value = btn.getAttribute("data-copies");
        priceInput.value = btn.getAttribute("data-price");
        dedInput.value = btn.getAttribute("data-ded");
        for (var j = 0; j < presets.length; j++) {
          presets[j].setAttribute("aria-pressed", presets[j] === btn ? "true" : "false");
        }
        render();
      });
    }

    copiesInput.addEventListener("input", render);
    priceInput.addEventListener("input", render);
    dedInput.addEventListener("input", render);
    render();
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { computeSteamPayout: computeSteamPayout };
  }
  if (typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", initEstimator);
    } else {
      initEstimator();
    }
  }
})();
