const API_BASE = "";
const message = document.getElementById("message");

function showMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
}

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.detail || "The request could not be completed.");
  }
  return body;
}

function appendCell(row, value) {
  const cell = document.createElement("td");
  cell.textContent = value == null || value === "" ? "—" : String(value);
  row.appendChild(cell);
  return cell;
}

function addDecisionButton(cell, enquiry, decision, label) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.addEventListener("click", async () => {
    button.disabled = true;
    try {
      const result = await request(
        `/enquiries/${enquiry.id}/approve`,
        {
          method: "POST",
          body: decision === "reject" ? JSON.stringify({ decision }) : undefined,
        },
      );
      showMessage(
        decision === "reject"
          ? `Enquiry #${enquiry.id} rejected.`
          : result.n8n_sent
            ? `Purchase order #${result.id} approved and sent to n8n.`
            : `Purchase order #${result.id} approved. Set N8N_WEBHOOK_URL to send email notifications.`,
      );
      await loadEnquiries();
    } catch (error) {
      showMessage(error.message, true);
      button.disabled = false;
    }
  });
  cell.appendChild(button);
}

async function loadEnquiries() {
  const enquiries = await request("/enquiries");
  const rows = document.getElementById("enquiry-rows");
  rows.replaceChildren();

  for (const enquiry of enquiries) {
    const row = document.createElement("tr");
    appendCell(row, `${enquiry.item} × ${enquiry.qty}`);
    appendCell(row, enquiry.best_supplier);
    appendCell(row, Number(enquiry.score).toFixed(1));
    appendCell(row, enquiry.summary);

    const action = document.createElement("td");
    if (enquiry.status === "recommended") {
      addDecisionButton(action, enquiry, "approve", "Approve");
      addDecisionButton(action, enquiry, "reject", "Reject");
    } else if (enquiry.status === "needs_human") {
      addDecisionButton(action, enquiry, "reject", "Reject");
    } else {
      action.textContent = "—";
    }
    row.appendChild(action);
    appendCell(row, enquiry.status.replaceAll("_", " "));
    rows.appendChild(row);
  }
}

document.getElementById("supplier-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form));
  for (const key of ["price", "delivery_days", "quality", "warranty"]) {
    if (data[key] !== "") data[key] = Number(data[key]);
  }
  try {
    await request("/suppliers", { method: "POST", body: JSON.stringify(data) });
    form.reset();
    showMessage("Supplier added.");
  } catch (error) {
    showMessage(error.message, true);
  }
});

document.getElementById("enquiry-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form));
  for (const key of ["qty", "budget", "delivery_days"]) data[key] = Number(data[key]);
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    const result = await request("/enquiries", {
      method: "POST",
      body: JSON.stringify(data),
    });
    form.reset();
    showMessage(result.summary);
    await loadEnquiries();
  } catch (error) {
    showMessage(error.message, true);
  } finally {
    button.disabled = false;
  }
});

loadEnquiries().catch((error) => showMessage(error.message, true));
