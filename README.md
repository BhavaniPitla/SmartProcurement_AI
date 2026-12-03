# Smart Procurement AI 🤖

An AI-powered procurement assistant that helps businesses find the **best supplier** for every purchase — not just the cheapest one.

Built to solve a real business problem: Manual supplier comparison is slow, biased, and wastes money.

## 🚀 Live Demo

- Backend API: `http://127.0.0.1:8000`
- Frontend Dashboard: `http://127.0.0.1:8000`

## ✨ Features

- **Add Suppliers:** Add supplier with price, delivery time, quality score, and warranty
- **Create Enquiry:** Enter item, quantity, budget, and deadline
- **Smart Recommendation:** AI scores suppliers based on Price + Delivery + Quality + Warranty
- **Budget Check:** Automatically filters out suppliers over budget
- **Explainable AI:** Shows why a supplier was selected with a clear reason
- **Dashboard:** View all suppliers and enquiries in one place

## 🧠 How AI Scoring Works

The system calculates a weighted score for each supplier:

| Factor | Weight |
| --- | --- |
| Price | 40% |
| Delivery Speed | 25% |
| Quality | 20% |
| Warranty | 15% |

Example: A slightly expensive but faster + higher quality supplier can win over a cheap but slow supplier. This mimics real procurement decisions.

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, SQLite
- **Frontend:** HTML, CSS, JavaScript
- **AI Logic:** Custom Weighted Scoring Algorithm
- **Tools:** VS Code, Git, GitHub

## 📁 Project Structure
SmartProcurement_AI/
├── app/
│   ├── main.py
│   ├── models.py
│   ├── database.py
│   └── scoring.py
├── frontend/
│   └── index.html
├── requirements.txt
└── README.md


## ⚙️ How to Run Locally

```bash
# 1. Clone the repo
git clone https://github.com/BhavaniPitla/SmartProcurement_AI.git
cd SmartProcurement_AI

# 2. Create virtual environment
python -m venv venv

# 3. Activate it
.\Scripts\Activate.ps1

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the app
uvicorn app.main:app --reload

Then open in browser: http://127.0.0.1:8000
🎯 Demo Test Case
Supplier 1: TechSupply India - Rs. 45000, 3 days, Quality 90, Warranty 80
Supplier 2: CheapStore - Rs. 38000, 10 days, Quality 60, Warranty 40
Enquiry: Laptop x 5, Budget 50000, Needed in 5 days
Result: System recommends TechSupply India because it meets the deadline and has better quality, even though it is more expensive.
🔮 Future Improvements
Email automation to selected supplierPDF quotation generationn8n workflow for approvalPrice history and analytics chartUser login and roles👩‍💻 Author



