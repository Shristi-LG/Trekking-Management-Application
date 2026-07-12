# GiriMarg — Trekking Management Application 🏔️

GiriMarg is a modern, premium web application designed for adventure organizations to efficiently manage trekking activities. It bridges the gap between Trek Organizers (Admins), Trek Guides (Staff), and Adventurers (Trekkers) by providing a centralized platform for booking, scheduling, and profile management.

## 🌟 Key Features

### 👤 Role-Based Access Control
The application supports three distinct user roles, each with their own dedicated dashboards and permissions:

#### 1. Trekker (User)
* **Discover Treks:** Browse open treks with powerful filters (search by name, location, and difficulty).
* **Book & Manage:** Seamlessly book slots for upcoming treks and track booking history. Free cancellations return slots automatically to the pool.
* **Know Your Guide:** View beautiful, detailed public profiles of your assigned trek guides, complete with their bio, expertise, social links, and experience statistics.

#### 2. Trek Staff (Guide)
* **Trek Management:** View assigned treks and monitor booking capacity with real-time visual progress bars.
* **Status Control:** Update trek availability and mark treks as "Completed", which automatically updates the status for all participants.
* **Public Profile:** Curate a professional guide profile. Upload an avatar, set a tagline, write a bio, and link Instagram, Facebook, and YouTube to build trust with trekkers.

#### 3. Admin (Organizer)
* **Comprehensive Dashboard:** Get a bird's-eye view of total treks, active users, staff, and bookings.
* **Trek Operations:** Add new treks with cover images, define capacity, duration, and assign them to approved staff members.
* **Staff & User Management:** Approve pending staff registrations, review staff profiles, and blacklist problematic users or staff.
* **Booking Oversight:** Monitor all platform bookings in one place.

## 🛠️ Technology Stack
* **Backend:** Python, Flask
* **Database:** SQLite with SQLAlchemy ORM
* **Authentication:** Flask-Login with secure Werkzeug password hashing
* **Frontend:** Jinja2 Templating, HTML5,CSS
* **Styling & UI:** Bootstrap 5 (Grid & Components), Custom CSS Design Tokens, Google Fonts (Inter & Outfit), Bootstrap Icons

## 🚀 Setup & Installation

### Prerequisites
* Python 3.8+
* `pip` (Python package manager)

### Local Development Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd Trekking-Management-Application
   ```

2. **Create a Virtual Environment:**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the Database:**
   The application will automatically create the SQLite database (`trekking.db`) and seed the default Admin account when run for the first time.
   
5. **Run the Application:**
   ```bash
   python app.py
   ```
   The application will be accessible at `http://127.0.0.1:5000/`.


## 🎨 Design & UI
GiriMarg features a premium, custom-designed UI theme dubbed **"Nature & Adventure"**.
* **Color Palette:** Earthy tones including forest greens (`#2D6A4F`), deep greens, warm wood accents, and slate grays.
* **Typography:** Clean, highly readable **Inter** font for body text, combined with the rugged yet modern **Outfit** font for branding and badges.
* **Experience:** Soft shadows, rounded cards, glassmorphism authentication panels, and dynamic micro-animations provide a SaaS-tier user experience.