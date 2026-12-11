# Smart Community Service Request Management System

A web-based platform for managing maintenance and community service requests in residential societies, gated communities, apartment complexes, and hostels. Built using **Python, Django 5, MySQL, HTML, CSS, JavaScript, and Bootstrap 5**.

---

## 1. Project Overview

Manual complaint logging through telephone calls, WhatsApp messages, and register books often leads to delayed resolution, lack of accountability, and poor tracking of maintenance issues.

The **Smart Community Service Request Management System** provides a centralized digital solution for managing community service requests efficiently.

### Key Features

- **Priority-Driven Request Queues**: Provides visibility into critical infrastructure issues such as water leaks and electrical hazards.
- **Reported vs. Admin Priority Management**: Residents can report the urgency of a complaint, while administrators verify and confirm its priority.
- **Intelligent Staff Assignment Assistant**: Recommends maintenance personnel based on technical specialization and current active workload.
- **SMS Notification Simulation**: Generates simulated completion notifications to demonstrate how technicians can be informed when maintenance work is completed. No actual SMS is delivered through an external gateway.
- **Resident Service Feedback**: Allows residents to provide 1-to-5-star ratings and reviews after service completion.
- **Role-Based Access Control (RBAC)**: Provides separate interfaces for Residents, Maintenance Staff, and Administrators.
- **Lifecycle Status Tracking**: Tracks requests through different stages (Submitted → Under Review → Assigned → In Progress → Completed → Closed).
- **Visual Analytics and Reporting**: Uses Chart.js to display complaint distribution, monthly request trends, resident satisfaction, and staff performance.

---

## 2. Technology Stack

- **Backend**: Python 3.12, Django 5.2
- **Database**: MySQL / MariaDB (`smart_community_db`) via `mysqlclient`
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla ES6)
- **CSS Framework**: Bootstrap 5.3.3
- **Icons**: Bootstrap Icons 1.11.3
- **Visualization**: Chart.js 4.4.1
- **Template Engine**: Django Templates (DTL)
- **SMS Notification**: Simulated SMS notification service for demonstrating completion alerts.

---

## 3. System Architecture & Project Structure

```text
smart_community/
│
├── manage.py
├── requirements.txt
├── README.md
│
├── project_config/              # Core project settings and routing
│   ├── __init__.py
│   ├── settings.py              # MySQL configuration, authentication, media/static
│   ├── urls.py                  # Primary routing table
│   ├── wsgi.py
│   └── asgi.py
│
├── accounts/                    # Authentication and role management
│   ├── models.py                # Custom User model and user roles
│   ├── forms.py                 # Registration, login, profile and staff forms
│   ├── views.py                 # Authentication and user management
│   ├── decorators.py            # Role-based access decorators
│   └── urls.py
│
├── requests/                    # Core service request management
│   ├── models.py                # ServiceCategory, ServiceRequest, History,
│   │                            # Feedback and SMSNotification
│   ├── forms.py                 # Request, review, staff update and feedback forms
│   ├── helpers.py               # Request ID generation and staff recommendation
│   ├── views.py                 # Submission, review, assignment and feedback
│   ├── management/
│   │   └── commands/
│   │       └── seed_demo_data.py
│   └── urls.py
│
├── notifications/               # SMS notification simulation service
│   ├── __init__.py
│   └── services.py              # Notification generation and processing
│
├── dashboard/                   # Role-based dashboards and analytics
│   └── views.py
│
├── templates/                   # Django HTML templates
│   ├── base.html
│   ├── accounts/
│   ├── dashboard/
│   └── requests/
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
│
└── media/
    └── requests/                # Uploaded complaint images
```

---

## 4. User Roles & Capabilities

### A. Resident

- Register and log in to the system.
- View a personal dashboard with request counts such as Pending, In Progress, Resolved, and Urgent.
- Submit service requests with category, title, description, supporting photo, and priority.
- Track request progress and administrative updates.
- Provide a 1-to-5-star rating and comments after service completion.
- View the status and details of submitted requests.
- Access only their own submitted requests and feedback.

### B. Maintenance Staff

- View assigned maintenance tasks ordered by priority (URGENT → HIGH → MEDIUM → LOW).
- Inspect complaint details, resident location, contact information, and uploaded photos.
- Update task status (In Progress → Completed).
- Add technician remarks describing actions taken and spare parts used.
- Trigger the SMS notification simulation when work is marked as Completed.

### C. Administrator

- Monitor community maintenance operations through the admin dashboard.
- Verify resident-submitted priorities and adjust them when necessary.
- Assign requests using the Staff Assignment Assistant, which considers staff specialization and workload.
- Manage the maintenance staff directory.
- Register new technical personnel.
- Manage resident accounts, including activation and deactivation.
- Manage service categories.
- View resident feedback and ratings.
- Monitor available SMS notification records through the system.
- Generate operational reports and view performance charts.
- Close completed service requests after quality inspection.

---

## 5. End-to-End Workflow

The system follows a structured workflow from complaint submission to final closure.

```text
Resident
   |
   v
Submits Service Request
   |
   v
System
   |
   |-- Generates Request ID (e.g., REQ1024)
   |-- Stores category, description and priority
   |-- Sets initial status = Submitted
   |
   v
Administrator
   |
   |-- Reviews complaint
   |-- Verifies reported priority
   |-- Confirms administrative priority
   |-- Assigns suitable maintenance staff
   |
   v
Maintenance Staff
   |
   |-- Views assigned task
   |-- Updates status = In Progress
   |-- Resolves the issue
   |-- Adds completion remarks
   |-- Updates status = Completed
   |
   v
SMS Notification Simulation
   |
   |-- Generates a sample completion notification
   |-- Records notification details in the system
   |-- Does not send an actual SMS through an external gateway
   |
   v
Resident
   |
   |-- Views completed request
   |-- Reads technician remarks
   |-- Submits rating and feedback
   |
   v
Administrator
   |
   |-- Reviews resident feedback
   |-- Closes the completed request
   |
   v
Request Closed
```

---

## 6. Installation & Setup Guide

### Prerequisites

- Python 3.10 or above (tested with Python 3.12).
- MySQL or MariaDB Server.
- XAMPP or another MySQL environment.
- Visual Studio Code or any suitable code editor.

### Step 1: Clone the Repository

```bash
git clone https://github.com/aiswaryasree2005-max/smart-community-service-management.git
```

Navigate to the project directory:

```bash
cd smart-community-service-management
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure the Database

Start MySQL through XAMPP or your installed MySQL server.

Open MySQL/phpMyAdmin and create the database:

```sql
CREATE DATABASE smart_community_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

Configure the database connection in the Django settings or environment variables according to your project configuration.

### Step 5: Run Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 6: Create an Administrator Account

```bash
python manage.py createsuperuser
```

Follow the prompts to create an administrator account.

### Step 7: Seed Demo Data (Optional)

If the demo data management command is available in your project, run:

```bash
python manage.py seed_demo_data
```

This command populates sample community categories, accounts, service requests, feedback, and notification records for demonstration purposes.

### Step 8: Start the Development Server

```bash
python manage.py runserver
```

Open the application in your browser:

**http://127.0.0.1:8000/**

---

## 7. Pre-configured Demo Accounts

The following accounts are intended for project demonstration, provided the demo data has been loaded successfully.

| Role | Username | Email | Password | Details |
|---|---|---|---|---|
| Administrator | `admin` | `admin@example.com` | `admin123` | Full system control and assignments |
| Resident | `rahul_sharma` | `resident@example.com` | `resident123` | Flat 302, Block A |
| Resident | `priya_nair` | `priya@example.com` | `resident123` | Flat 104, Block C |
| Staff (Plumber) | `arun` | `arun@example.com` | `staff123` | Plumbing |
| Staff (Electrician) | `suresh` | `suresh@example.com` | `staff123` | Electrical |
| Staff (Plumber) | `rahul_plumber` | `rahulv@example.com` | `staff123` | Plumbing |
| Staff (Security) | `ramesh` | `ramesh@example.com` | `staff123` | Security |

**Note:** These are demonstration credentials. Change or disable default accounts before using the application in a real environment.

---

## 8. SMS Notification Simulation & Feedback Architecture Highlights

### SMS Notification Simulation

The system includes an SMS notification simulation feature to demonstrate the workflow of sending completion alerts.

- **Automatic Trigger**: The notification process is triggered when maintenance staff marks a service request as Completed.
- **Sample Message Generation**: The system generates a sample completion notification using relevant request information.
- **Notification Records**: Notification details and status can be recorded in the system for demonstration and monitoring.
- **Simulation Mode**: The feature does not currently deliver actual SMS messages through an external SMS gateway.

### Resident Feedback

- **Feedback Submission**: Residents can submit ratings and comments after their service request is completed.
- **Rating Validation**: Ratings are restricted to a scale of 1 to 5 stars.
- **Feedback Integrity**: The system is designed to prevent duplicate feedback submissions for the same request.
- **Feedback Monitoring**: Administrators can view submitted feedback and monitor resident satisfaction.

---

## 9. Future Enhancements

The following features can be considered for future development:

- Integration with a working SMS gateway for real-time message delivery.
- Email notifications for important request updates.
- Mobile-friendly application or dedicated mobile app.
- Advanced analytics for predicting maintenance requirements.
- Additional reporting and export options.

---

## 10. Conclusion

The Smart Community Service Request Management System provides a centralized platform for handling maintenance complaints in residential communities. It improves request tracking, staff coordination, accountability, and communication between residents, maintenance personnel, and administrators.

By combining role-based access, priority management, intelligent staff recommendations, feedback collection, analytics, and simulated SMS notifications, the system demonstrates how digital technology can make community maintenance management more organized and efficient.