import os
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import User
from requests.models import ServiceCategory, ServiceRequest, RequestStatusHistory, PriorityHistory, RequestFeedback, SMSNotification

class Command(BaseCommand):
    help = "Seed database with initial categories, roles, users, and realistic demo service requests"

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.NOTICE("Seeding database with demo data..."))

        # 1. Categories
        categories_data = [
            ("Water Supply", "Issues related to potable water supply, tank levels, motor pumps, and supply hours."),
            ("Electrical Issues", "Corridor lights, electrical panels, power fluctuation, switches, and wiring problems."),
            ("Plumbing", "Pipe bursts, bathroom leakages, drainage blockages, tap repairs, and sewage."),
            ("Garbage Collection", "Waste clearance, dumpster overflowing, organic waste processing, and sanitization."),
            ("Street Lights", "Community pathway lights, high-mast lamps, and peripheral boundary illumination."),
            ("Road Maintenance", "Internal society roads, speed breakers, paving stones, and parking asphalt."),
            ("Security", "Gate barriers, RFID sensors, CCTV cameras, intercoms, and guard operations."),
            ("Other", "General miscellaneous community services and clubhouse facilities."),
        ]

        category_map = {}
        for name, desc in categories_data:
            cat, created = ServiceCategory.objects.get_or_create(
                category_name=name,
                defaults={'description': desc, 'active': True}
            )
            category_map[name] = cat
            if created:
                self.stdout.write(f"Created category: {name}")

        # 2. Administrator
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'first_name': 'Community',
                'last_name': 'Admin',
                'role': User.ROLE_ADMIN,
                'phone': '+91 9876500000',
                'address': 'Community Management Office, Admin Block',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Created Admin: admin / admin123"))

        # 3. Maintenance Staff Members
        staff_data = [
            ('arun', 'arun@example.com', 'Arun', 'Kumar', 'Plumbing', '+91 9876500001', 'Staff Quarters Block B1'),
            ('suresh', 'suresh@example.com', 'Suresh', 'Patil', 'Electrical', '+91 9876500002', 'Staff Quarters Block B2'),
            ('rahul_plumber', 'rahulv@example.com', 'Rahul', 'Verma', 'Plumbing', '+91 9876500003', 'Staff Quarters Block B3'),
            ('ramesh', 'ramesh@example.com', 'Ramesh', 'Yadav', 'Security', '+91 9876500004', 'Security Cabin Gate 1'),
        ]

        staff_map = {}
        for username, email, first, last, spec, phone, addr in staff_data:
            staff, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': first,
                    'last_name': last,
                    'role': User.ROLE_STAFF,
                    'specialization': spec,
                    'phone': phone,
                    'address': addr,
                    'is_active': True,
                }
            )
            if created:
                staff.set_password('staff123')
                staff.save()
                self.stdout.write(self.style.SUCCESS(f"Created Staff: {username} ({spec}) / staff123"))
            staff_map[username] = staff

        # 4. Residents
        resident_data = [
            ('rahul_sharma', 'resident@example.com', 'Rahul', 'Sharma', '+91 9876511111', 'Flat 302, Block A, Green Meadows'),
            ('priya_nair', 'priya@example.com', 'Priya', 'Nair', '+91 9876522222', 'Flat 104, Block C, Green Meadows'),
            ('amit_patel', 'amit@example.com', 'Amit', 'Patel', '+91 9876533333', 'Flat 501, Block B, Green Meadows'),
        ]

        resident_map = {}
        for username, email, first, last, phone, addr in resident_data:
            res, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': first,
                    'last_name': last,
                    'role': User.ROLE_RESIDENT,
                    'phone': phone,
                    'address': addr,
                    'is_active': True,
                }
            )
            if created:
                res.set_password('resident123')
                res.save()
                self.stdout.write(self.style.SUCCESS(f"Created Resident: {username} / resident123"))
            resident_map[username] = res

        # 5. Demonstration Requests
        sample_requests = [
            {
                'request_id': 'REQ1024',
                'resident': resident_map['rahul_sharma'],
                'category': category_map['Plumbing'],
                'title': 'Major water leakage under main bathroom pipe',
                'description': 'Water is continuously leaking from the main supply valve and flooding the floor. Needs urgent repair to avoid damage.',
                'reported_priority': 'URGENT',
                'admin_priority': 'URGENT',
                'status': 'SUBMITTED',
                'assigned_staff': None,
                'admin_remarks': '',
                'staff_remarks': '',
                'history': [
                    ('None', 'SUBMITTED', resident_map['rahul_sharma'], 'Complaint submitted by resident with Urgent priority.')
                ],
                'priority_history': [
                    ('None', 'URGENT', resident_map['rahul_sharma'], 'Resident selected URGENT priority due to flooding.')
                ]
            },
            {
                'request_id': 'REQ1025',
                'resident': resident_map['priya_nair'],
                'category': category_map['Electrical Issues'],
                'title': 'Sparking and broken corridor light switch',
                'description': 'The corridor switch outside Flat 104 is cracked and sparking when turned on.',
                'reported_priority': 'HIGH',
                'admin_priority': 'HIGH',
                'status': 'ASSIGNED',
                'assigned_staff': staff_map['suresh'],
                'admin_remarks': 'Assigned to Suresh (Electrical specialist). Please inspect immediately with safety gloves.',
                'staff_remarks': '',
                'history': [
                    ('None', 'SUBMITTED', resident_map['priya_nair'], 'Request filed.'),
                    ('SUBMITTED', 'UNDER_REVIEW', admin_user, 'Admin verified safety hazard.'),
                    ('UNDER_REVIEW', 'ASSIGNED', admin_user, 'Assigned to Suresh Patil.')
                ],
                'priority_history': [
                    ('None', 'HIGH', resident_map['priya_nair'], 'Resident reported high hazard.'),
                ]
            },
            {
                'request_id': 'REQ1026',
                'resident': resident_map['amit_patel'],
                'category': category_map['Garbage Collection'],
                'title': 'Overflowing community bin near Block B',
                'description': 'Sanitation container is overflowing and causing unpleasant odor near the entrance.',
                'reported_priority': 'LOW',
                'admin_priority': 'LOW',
                'status': 'IN_PROGRESS',
                'assigned_staff': staff_map['arun'],
                'admin_remarks': 'Scheduled for clearance.',
                'staff_remarks': 'Garbage truck arrived. Clearing waste and disinfecting container bay.',
                'history': [
                    ('None', 'SUBMITTED', resident_map['amit_patel'], 'Request filed.'),
                    ('SUBMITTED', 'ASSIGNED', admin_user, 'Assigned to Arun.'),
                    ('ASSIGNED', 'IN_PROGRESS', staff_map['arun'], 'Clearance operations underway.')
                ],
                'priority_history': [
                    ('None', 'LOW', resident_map['amit_patel'], 'Normal routine request.')
                ]
            },
            {
                'request_id': 'REQ1027',
                'resident': resident_map['rahul_sharma'],
                'category': category_map['Street Lights'],
                'title': 'Street light pole #4 flickering near Gate 2',
                'description': 'Pathway light keeps turning off intermittently, causing dark spot on driveway.',
                'reported_priority': 'MEDIUM',
                'admin_priority': 'MEDIUM',
                'status': 'COMPLETED',
                'assigned_staff': staff_map['suresh'],
                'admin_remarks': 'Assigned to electrician.',
                'staff_remarks': 'Replaced damaged 45W LED driver and tightened loose junction box terminal. Tested and working perfectly.',
                'history': [
                    ('None', 'SUBMITTED', resident_map['rahul_sharma'], 'Request submitted.'),
                    ('SUBMITTED', 'ASSIGNED', admin_user, 'Assigned to Suresh Patil.'),
                    ('ASSIGNED', 'IN_PROGRESS', staff_map['suresh'], 'Checking wiring and bulb ballast.'),
                    ('IN_PROGRESS', 'COMPLETED', staff_map['suresh'], 'Replaced driver, light operational.')
                ],
                'priority_history': [
                    ('None', 'MEDIUM', resident_map['rahul_sharma'], 'Standard maintenance priority.')
                ]
            },
            {
                'request_id': 'REQ1028',
                'resident': resident_map['priya_nair'],
                'category': category_map['Security'],
                'title': 'RFID sensor failure on Gate 1 automatic boom barrier',
                'description': 'Boom barrier is failing to read resident RFID tags, causing traffic bottleneck at main gate.',
                'reported_priority': 'URGENT',
                'admin_priority': 'URGENT',
                'status': 'UNDER_REVIEW',
                'assigned_staff': None,
                'admin_remarks': 'Reviewing RFID controller logs and vendor warranty.',
                'staff_remarks': '',
                'history': [
                    ('None', 'SUBMITTED', resident_map['priya_nair'], 'Urgent complaint submitted.'),
                    ('SUBMITTED', 'UNDER_REVIEW', admin_user, 'Admin investigating sensor unit.')
                ],
                'priority_history': [
                    ('None', 'URGENT', resident_map['priya_nair'], 'Resident flagged main entrance gridlock.')
                ]
            },
            {
                'request_id': 'REQ1029',
                'resident': resident_map['amit_patel'],
                'category': category_map['Road Maintenance'],
                'title': 'Minor pothole repair near visitor parking bay 12',
                'description': 'Small surface depression in internal road after rain.',
                'reported_priority': 'LOW',
                'admin_priority': 'LOW',
                'status': 'CLOSED',
                'assigned_staff': staff_map['arun'],
                'admin_remarks': 'Work inspected and verified. Request marked closed.',
                'staff_remarks': 'Filled with cold asphalt mix and compacted properly.',
                'completed_at': timezone.now(),
                'history': [
                    ('None', 'SUBMITTED', resident_map['amit_patel'], 'Request submitted.'),
                    ('SUBMITTED', 'ASSIGNED', admin_user, 'Assigned to civil team.'),
                    ('ASSIGNED', 'IN_PROGRESS', staff_map['arun'], 'Patching road surface.'),
                    ('IN_PROGRESS', 'COMPLETED', staff_map['arun'], 'Patch completed and dry.'),
                    ('COMPLETED', 'CLOSED', admin_user, 'Quality verified by Admin. Closed.')
                ],
                'priority_history': [
                    ('None', 'LOW', resident_map['amit_patel'], 'Low routine priority.')
                ]
            },
            {
                'request_id': 'REQ1030',
                'resident': resident_map['rahul_sharma'],
                'category': category_map['Water Supply'],
                'title': 'Severe water pressure drop in Block A 3rd floor',
                'description': 'Water pressure drops to a trickle during morning peak hours (7 AM - 9 AM).',
                'reported_priority': 'HIGH',
                'admin_priority': 'HIGH',
                'status': 'SUBMITTED',
                'assigned_staff': None,
                'admin_remarks': '',
                'staff_remarks': '',
                'history': [
                    ('None', 'SUBMITTED', resident_map['rahul_sharma'], 'Request submitted with High priority.')
                ],
                'priority_history': [
                    ('None', 'HIGH', resident_map['rahul_sharma'], 'Resident flagged high impact on morning routine.')
                ]
            },
        ]

        for item in sample_requests:
            req_obj, created = ServiceRequest.objects.get_or_create(
                request_id=item['request_id'],
                defaults={
                    'resident': item['resident'],
                    'category': item['category'],
                    'title': item['title'],
                    'description': item['description'],
                    'reported_priority': item['reported_priority'],
                    'admin_priority': item['admin_priority'],
                    'status': item['status'],
                    'assigned_staff': item['assigned_staff'],
                    'admin_remarks': item['admin_remarks'],
                    'staff_remarks': item['staff_remarks'],
                    'completed_at': item.get('completed_at', None),
                }
            )

            if created:
                for prev_st, new_st, changer, remarks in item.get('history', []):
                    RequestStatusHistory.objects.create(
                        request=req_obj,
                        previous_status=prev_st,
                        new_status=new_st,
                        changed_by=changer,
                        remarks=remarks
                    )

                for prev_pr, new_pr, changer, reason in item.get('priority_history', []):
                    PriorityHistory.objects.create(
                        request=req_obj,
                        previous_priority=prev_pr,
                        new_priority=new_pr,
                        changed_by=changer,
                        reason=reason
                    )
                self.stdout.write(f"Created sample request: {req_obj.request_id} ({req_obj.admin_priority} - {req_obj.status})")

        # 6. Seed Sample SMS Notifications
        req1027 = ServiceRequest.objects.filter(request_id='REQ1027').first()
        if req1027 and not SMSNotification.objects.filter(request=req1027).exists():
            SMSNotification.objects.create(
                staff=staff_map['suresh'],
                request=req1027,
                phone_number=staff_map['suresh'].phone,
                message=(
                    f"Smart Community Service System\n\n"
                    f"Request REQ1027 has been marked as COMPLETED successfully.\n\n"
                    f"Category: Street Lights\n"
                    f"Priority: Medium\n"
                    f"Completed by: Suresh Patil\n\n"
                    f"Thank you."
                ),
                notification_type=SMSNotification.TYPE_COMPLETED,
                status=SMSNotification.STATUS_SENT,
                sent_at=timezone.now()
            )
            self.stdout.write("Created sample SMS notification for REQ1027")

        req1029 = ServiceRequest.objects.filter(request_id='REQ1029').first()
        if req1029 and not SMSNotification.objects.filter(request=req1029).exists():
            SMSNotification.objects.create(
                staff=staff_map['arun'],
                request=req1029,
                phone_number=staff_map['arun'].phone,
                message=(
                    f"Smart Community Service System\n\n"
                    f"Request REQ1029 has been marked as COMPLETED successfully.\n\n"
                    f"Category: Road Maintenance\n"
                    f"Priority: Low\n"
                    f"Completed by: Arun Kumar\n\n"
                    f"Thank you."
                ),
                notification_type=SMSNotification.TYPE_COMPLETED,
                status=SMSNotification.STATUS_SENT,
                sent_at=timezone.now()
            )
            self.stdout.write("Created sample SMS notification for REQ1029")

        # 7. Seed Sample Resident Feedbacks
        if req1027 and not RequestFeedback.objects.filter(request=req1027).exists():
            RequestFeedback.objects.create(
                request=req1027,
                resident=resident_map['rahul_sharma'],
                rating=5,
                comments="Electrician replaced the driver and lamp within 2 hours. Very quick response and courteous service!"
            )
            self.stdout.write("Created sample feedback for REQ1027 (5 Stars)")

        if req1029 and not RequestFeedback.objects.filter(request=req1029).exists():
            RequestFeedback.objects.create(
                request=req1029,
                resident=resident_map['amit_patel'],
                rating=4,
                comments="Pothole was patched nicely with asphalt. Road is safe for visitor vehicles now."
            )
            self.stdout.write("Created sample feedback for REQ1029 (4 Stars)")

        self.stdout.write(self.style.SUCCESS("All seed data created successfully!"))
