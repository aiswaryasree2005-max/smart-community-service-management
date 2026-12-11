# Smart Community Service Request Management System

A web-based platform for managing maintenance and community service requests in residential societies, gated communities, apartment complexes, and hostels. Built strictly with **Python**, **Django 5**, **MySQL**, and **Bootstrap 5**.

---

## 1. Project Overview

Manual complaint logging via telephone calls, WhatsApp messages, and register books leads to delayed resolution, lack of accountability, and poor tracking of critical emergencies.

The **Smart Community Service Request Management System** provides a centralized digital solution featuring:
- **Priority-Driven Request Queues**: Immediate visibility for critical infrastructure failures (e.g. water leaks, electrical hazards).
- **Separation of Reported vs. Admin Priority**: Residents report urgency, while administrators verify and confirm priorities with full audit logging.
- **Intelligent Staff Assignment Assistant**: Recommends maintenance personnel based on technical specialization and current active workload.
- **Automated SMS Notifications**: Dispatches completion confirmations to technicians via modular, environment-configurable SMS services with full transmission audit logs.
- **Resident Service Feedback**: 1-to-5 star rating and review system with deduplication and satisfaction monitoring.
- **Role-Based Access Control (RBAC)**: Dedicated interfaces for Residents, Maintenance Staff, and Administrators.
- **Lifecycle Status Tracking**: Full progression tracking (Submitted &rarr; Under Review &rarr; Assigned &rarr; In Progress &rarr; Completed &rarr; Closed) with timestamps and remarks.
- **Visual Analytics & Reporting**: Interactive charts (Chart.js) for complaint distribution, monthly volume trends, resident satisfaction, and staff resolution metrics.

---

## 2. Technology Stack

- **Backend**: Python 3.12, Django 5.2
- **Database**: MySQL / MariaDB (`smart_community_db`) via `mysqlclient`
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla ES6), Bootstrap 5.3.3, Bootstrap Icons 1.11.3
- **Visualization**: Chart.js 4.4.1
- **Template Engine**: Django Templates (DTL)
- **SMS Gateway**: Modular service configurable via environment variables (`SMS_API_KEY`, `SMS_API_SECRET`, `SMS_SENDER_ID`)

---

## 3. System Architecture & Project Structure

```
smart_community/
?
??? manage.py
??? requirements.txt
??? README.md
?
??? project_config/              # Core project settings & routing
?   ??? __init__.py              # MariaDB compatibility patches
?   ??? settings.py              # MySQL config, auth model, media/static
?   ??? urls.py                  # Primary routing table
?   ??? wsgi.py
?   ??? asgi.py
?
??? accounts/                    # Authentication and role management
?   ??? models.py                # Custom User model (Resident, Staff, Admin)
?   ??? forms.py                 # Registration, Login, Profile & Staff creation
?   ??? views.py                 # Auth logic, staff & resident management
?   ??? decorators.py            # RBAC decorators (@resident_required, etc.)
?   ??? urls.py
?
??? requests/                    # Core service request engine
?   ??? models.py                # ServiceCategory, ServiceRequest, Histories, Feedback, SMSNotification
?   ??? forms.py                 # ServiceRequestForm, AdminReviewForm, StaffUpdateForm, FeedbackForm
?   ??? helpers.py               # ID generator (REQ1001+), Staff recommendation algorithm
?   ??? views.py                 # Submission, Review, Assignment, Detail, Feedback, SMS Logs
?   ??? management/commands/
?   ?   ??? seed_demo_data.py    # MCA presentation demo seeder (with feedback & SMS)
?   ??? urls.py
?
??? notifications/               # Modular SMS notification service
?   ??? __init__.py
?   ??? services.py              # send_sms, send_completion_sms, validation, phone masking
?
??? dashboard/                   # Role-tailored dashboards & analytics
?   ??? views.py                 # Resident, Staff, and Admin dashboards, Reports
?   ??? urls.py
?
??? templates/                   # Clean, responsive Bootstrap 5 templates
?   ??? base.html                # Master layout with navbar & sidebar
?   ??? accounts/                # Login, Register, Profile, Manage Staff/Residents
?   ??? dashboard/               # Resident, Staff, Admin Dashboards & Reports
?   ??? requests/                # Submit, List, Details, Admin Review, Feedback List, SMS Logs
?
??? static/
?   ??? css/style.css            # Custom layout, priority badges & timeline styling
?   ??? js/main.js               # Client-side validation, image preview, card handlers
?
??? media/requests/              # Uploaded complaint images
```

---

## 4. User Roles & Capabilities

### A. Resident
- Register and login securely.
- View personal dashboard with live request counts (Pending, In Progress, Resolved, Urgent).
- Submit service requests with category, title, description, supporting photo, and priority.
- Track real-time lifecycle progress stepper and administrative updates.
- Provide 1-to-5 star rating and comments upon service completion (exactly once per request).
- Scoped access: Residents can only access their own submitted requests and feedback.

### B. Maintenance Staff
- View assigned tasks ordered by priority (`URGENT` &rarr; `HIGH` &rarr; `MEDIUM` &rarr; `LOW`).
- Inspect complaint details, resident location, phone, and defect photos.
- Update task status (`In Progress` &rarr; `Completed`).
- Add technician remarks detailing actions taken and spare parts used.
- Automatically receive SMS confirmation on registered mobile phone when work is marked Completed.

### C. Administrator
- Full oversight of community operations and priority radar.
- Verify resident-submitted priority and adjust when necessary (with reason logging).
- Assign requests using the **Staff Assignment Assistant** (matches category to staff specialization and workload).
- Manage staff directory and register new technical personnel.
- Manage residents (activate / deactivate accounts).
- Manage service categories (Add / Edit / Toggle active).
- View all resident feedback with filters (rating, staff, category, date).
- Monitor SMS notification transmission logs with masked phone numbers (`******1234`).
- Generate operational reports and satisfaction performance charts.
- Close completed service requests after quality inspection.

---

## 5. End-to-End Workflow (Sections 34 & 40)

```
Resident
  ? Submits Request (e.g. REQ1024, Plumbing, URGENT)
  ?
System
  ? Sets Reported Priority & Admin Priority, Status = Submitted
  ?
Administrator
  ? Reviews complaint, confirms Priority = URGENT
  ? Staff Assistant recommends Arun (Plumber, Available)
  ? Assigns Staff &rarr; Status = Assigned
  ?
Maintenance Staff (Arun)
  ? Starts work &rarr; Status = In Progress
  ? Resolves defect, adds remarks &rarr; Status = Completed
  ?
SMS Notification Service
  ? Dispatches automated completion SMS to Arun's phone
  ? Logs SMSNotification (Status: SENT, Masked: ******0001)
  ?
Resident
  ? Views completed request & technician remarks
  ? Submits 5-Star Rating & Comment
  ?
Administrator
  ? Reviews resident feedback and ratings
  ? Closes request &rarr; Status = Closed
```

---

## 6. Installation & Setup Guide

### Prerequisites
- Python 3.10+ (tested on Python 3.12)
- MySQL / MariaDB Server (e.g., XAMPP MySQL running on port 3306)

### Step 1: Navigate to Directory
```bash
cd C:\Users\ACER\.gemini\antigravity\scratch\smart_community
```

### Step 2: Configure Database & Settings
Open MySQL/phpMyAdmin and ensure `smart_community_db` exists:
```sql
CREATE DATABASE smart_community_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### Step 3: Run Database Migrations
```bash
python manage.py migrate
```

### Step 4: Seed Demo Data
Populate realistic community categories, accounts, sample requests, feedback, and SMS logs:
```bash
python manage.py seed_demo_data
```

### Step 5: Start the Development Server
```bash
python manage.py runserver
```
Open your browser at: **`http://127.0.0.1:8000/`**

---

## 7. Pre-configured Demo Accounts

| Role | Username | Email | Password | Details |
| :--- | :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `admin@example.com` | `admin123` | Full system control & assignments |
| **Resident** | `rahul_sharma` | `resident@example.com` | `resident123` | Flat 302, Block A |
| **Resident** | `priya_nair` | `priya@example.com` | `resident123` | Flat 104, Block C |
| **Staff (Plumber)** | `arun` | `arun@example.com` | `staff123` | Specialization: Plumbing (Phone: +91 9876500001) |
| **Staff (Electrician)** | `suresh` | `suresh@example.com` | `staff123` | Specialization: Electrical (Phone: +91 9876500002) |
| **Staff (Plumber)** | `rahul_plumber`| `rahulv@example.com`| `staff123` | Specialization: Plumbing (Phone: +91 9876500003) |
| **Staff (Security)** | `ramesh` | `ramesh@example.com`| `staff123` | Specialization: Security (Phone: +91 9876500004) |

---

## 8. SMS & Feedback Architecture Highlights

- **SMS Deduplication**: Completion SMS is guaranteed to trigger only once per request, even if a technician re-saves progress updates.
- **Privacy & Masking**: All technician and resident phone numbers displayed in admin logs or request timelines are masked (`******1234`) to prevent sensitive data exposure.
- **Provider Decoupling**: The SMS service utilizes environment variables (`SMS_API_KEY`, `SMS_API_SECRET`, `SMS_SENDER_ID`) and runs safely in dev/demo mode without unhandled exceptions or external service lock-in.
- **Feedback Integrity**: Residents can only rate their own completed requests, exactly once, with ratings validated between 1 and 5 stars.
