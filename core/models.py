from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from ckeditor_uploader.fields import RichTextUploadingField
from staff.models import StaffMember
import re
from django.utils import timezone
from django.utils.text import slugify

# Create your models here.
class Policy(models.Model):
    title = models.CharField(max_length=200, help_text="e.g. Academic Integrity Policy")
    description = models.TextField(blank=True, help_text="Short summary of what is inside")
    file = models.FileField(upload_to='policies/', help_text="Upload the PDF here")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class DailySchedule(models.Model):
        # Options matching your screenshot
    DAY_CHOICES = [
            ('MONDAY-FRIDAY', 'Monday - Friday'),
            ('MONDAY', 'Monday'),
            ('TUESDAY', 'Tuesday'),
            ('WEDNESDAY', 'Wednesday'),
            ('THURSDAY', 'Thursday'),
            ('FRIDAY', 'Friday'),
            ('SATURDAY', 'Saturday'),
            ('SUNDAY', 'Sunday'),
        ]
    
    PERIOD_CHOICES = [
        ('AM', 'AM'),
        ('PM', 'PM'),
        ('AM/PM', 'AM/PM'), # For whole day events
    ]

    # New Fields for the Layout
    day_category = models.CharField(max_length=20, choices=DAY_CHOICES, default='MONDAY-FRIDAY')
    period = models.CharField(max_length=10, choices=PERIOD_CHOICES, default='AM')
    
    # Existing Fields
    start_time = models.TimeField()
    end_time = models.TimeField()
    activity = models.CharField(max_length=200)
    location = models.CharField(max_length=200, default="Campus")
    is_highlighted = models.BooleanField(default=False)

    class Meta:
        # Sort by Day order (Monday first), then AM/PM, then Time
        ordering = ['day_category', 'start_time'] 

    def __str__(self):
        return f"{self.day_category} - {self.activity}"
class PageBanner(models.Model):
    PAGE_CHOICES = [
        ('WHO_WE_ARE', 'Who We Are'),
        ('STATEMENT', 'Statement of Faith'),
        ('POLICIES', 'University Policies'),
        ('SCHEDULE', 'Daily Schedule'),
        ('GUILD', 'Students Guild')
    ]
    
    page = models.CharField(max_length=50, choices=PAGE_CHOICES, unique=True, help_text="Select which page this banner belongs to")
    image = models.ImageField(upload_to='page_banners/', help_text="Upload a wide image (approx 1200x400px)")
    caption = models.CharField(max_length=200, blank=True, help_text="Optional text to display on the image")

    def __str__(self):
        return self.get_page_display()    
class SliderImage(models.Model):
    title = models.CharField(max_length=100, blank=True, help_text="Main heading on the slide")
    subtitle = models.CharField(max_length=200, blank=True, help_text="Smaller text below heading")
    image = models.ImageField(upload_to='home_slider/', help_text="Upload a large, high-quality image (1920x800px recommended)")
    link = models.CharField(max_length=200, blank=True, help_text="Link for the button (e.g., /admissions/apply/)")
    button_text = models.CharField(max_length=50, default="Learn More", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or "Untitled Slide"    
    
    
class AnimatedHeroCampaign(models.Model):
    title = models.CharField(max_length=140, help_text="Headline revealed after the images")
    subtitle = models.CharField(max_length=240, blank=True, help_text="Short line revealed after the headline")
    body_text = models.TextField(blank=True, help_text="Supporting message revealed after the subtitle")
    background_image = models.ImageField(upload_to='animated_hero/backgrounds/', help_text="Full-width designed background")
    left_image = models.ImageField(upload_to='animated_hero/foregrounds/', blank=True, help_text="Optional transparent foreground image revealed first")
    right_image = models.ImageField(upload_to='animated_hero/foregrounds/', blank=True, help_text="Optional transparent foreground image revealed second")
    center_image = models.ImageField(upload_to='animated_hero/foregrounds/', blank=True, help_text="Optional transparent foreground image revealed third")
    cta_text = models.CharField(max_length=50, blank=True)
    cta_url = models.CharField(max_length=300, blank=True)
    is_active = models.BooleanField(default=False)
    starts_at = models.DateTimeField(null=True, blank=True, help_text="Optional start time, in East Africa Time")
    ends_at = models.DateTimeField(null=True, blank=True, help_text="Optional end time, in East Africa Time")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Animated Hero Campaign'
        verbose_name_plural = 'Animated Hero Campaigns'

    def clean(self):
        super().clean()
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({'ends_at': 'End time must be later than start time.'})
        if bool(self.cta_text) != bool(self.cta_url):
            raise ValidationError('Enter both CTA text and URL, or leave both blank.')

    def __str__(self):
        return self.title


class SeasonalHeroCampaign(models.Model):
    SEASON_CHOICES = [
        ('CHRISTMAS', 'Christmas'),
        ('EASTER', 'Easter'),
        ('NEW_YEAR', 'New Year'),
        ('HOLIDAY', 'Holiday'),
        ('OTHER', 'Other celebration'),
    ]
    ALIGNMENT_CHOICES = [
        ('left', 'Left'),
        ('center', 'Center'),
        ('right', 'Right'),
    ]

    season = models.CharField(max_length=20, choices=SEASON_CHOICES, default='CHRISTMAS')
    title = models.CharField(max_length=180, help_text="Short greeting, e.g. 'Merry Christmas & Happy New Year'")
    message = models.CharField(max_length=300, blank=True, help_text="Optional short seasonal message")
    background_image = models.ImageField(upload_to='seasonal_hero/backgrounds/', help_text="Designed, wide banner background")
    text_alignment = models.CharField(max_length=10, choices=ALIGNMENT_CHOICES, default='center')
    is_active = models.BooleanField(default=False)
    starts_at = models.DateTimeField(null=True, blank=True, help_text="Optional start time, in East Africa Time")
    ends_at = models.DateTimeField(null=True, blank=True, help_text="Optional end time, in East Africa Time")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Seasonal Hero Campaign'
        verbose_name_plural = 'Seasonal Hero Campaigns'

    def clean(self):
        super().clean()
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({'ends_at': 'End time must be later than start time.'})

    def __str__(self):
        return f'{self.get_season_display()}: {self.title}'


class SeasonalHeroElement(models.Model):
    MOTION_CHOICES = [
        ('float', 'Float gently'),
        ('drift', 'Drift across'),
        ('sway', 'Sway side to side'),
        ('spin', 'Slow rotation'),
        ('pulse', 'Soft pulse'),
        ('rise', 'Rise into view'),
    ]

    campaign = models.ForeignKey(SeasonalHeroCampaign, on_delete=models.CASCADE, related_name='elements')
    label = models.CharField(max_length=80, blank=True, help_text="Admin-only label, e.g. Snowflake 1")
    image = models.ImageField(upload_to='seasonal_hero/elements/', help_text="Transparent PNG or WebP decoration works best")
    left_percent = models.PositiveSmallIntegerField(default=50, validators=[MinValueValidator(0), MaxValueValidator(100)])
    top_percent = models.PositiveSmallIntegerField(default=50, validators=[MinValueValidator(0), MaxValueValidator(100)])
    width_percent = models.PositiveSmallIntegerField(default=18, validators=[MinValueValidator(3), MaxValueValidator(80)])
    motion = models.CharField(max_length=10, choices=MOTION_CHOICES, default='float')
    delay_seconds = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(20)])
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'pk']
        verbose_name = 'Animated Decoration'
        verbose_name_plural = 'Animated Decorations'

    def __str__(self):
        return self.label or f'Decoration {self.order + 1}'


class HomepageChristmasOverlay(models.Model):
    TREE_CORNER_CHOICES = (
        ('top_left', 'Top left'),
        ('top_right', 'Top right'),
        ('bottom_left', 'Bottom left'),
        ('bottom_right', 'Bottom right'),
    )
    is_active = models.BooleanField(default=True)
    show_snow = models.BooleanField(default=True)
    wreath_image = models.ImageField(
        upload_to='seasonal_overlays/christmas/',
        blank=True,
        help_text="Optional legacy wreath image; the regular homepage uses the Christmas tree field instead.",
    )
    christmas_tree_image = models.ImageField(
        verbose_name='Christmas tree PNG/WebP',
        upload_to='seasonal_overlays/christmas/trees/',
        blank=True,
        help_text="Upload a transparent Christmas tree PNG or WebP. It appears as an animated decoration over the slider.",
    )
    christmas_tree_corner = models.CharField(
        verbose_name='Christmas tree corner',
        max_length=12,
        choices=TREE_CORNER_CHOICES,
        default='bottom_right',
        help_text="Choose where the animated Christmas tree appears.",
    )
    starts_at = models.DateTimeField(null=True, blank=True, help_text="Times use East Africa Time.")
    ends_at = models.DateTimeField(null=True, blank=True, help_text="Times use East Africa Time.")

    class Meta:
        verbose_name = 'Homepage Christmas Overlay'
        verbose_name_plural = 'Homepage Christmas Overlay'

    def clean(self):
        super().clean()
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({'ends_at': 'End time must be later than start time.'})

    def __str__(self):
        return 'Homepage Christmas Overlay'


class HomepageChristmasDecoration(models.Model):
    overlay = models.ForeignKey(
        HomepageChristmasOverlay,
        on_delete=models.CASCADE,
        related_name='decorations',
    )
    label = models.CharField(max_length=80, blank=True, help_text="e.g. Gold bauble, star, or holly")
    image = models.ImageField(
        upload_to='seasonal_overlays/christmas/decorations/',
        help_text="Upload one transparent PNG or WebP decoration.",
    )
    left_percent = models.PositiveSmallIntegerField(
        default=15,
        validators=[MinValueValidator(5), MaxValueValidator(95)],
        help_text="Horizontal starting point. Keep the center open; example lanes: 12%, 28%, 72%, and 88%.",
    )
    size_vw = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(2), MaxValueValidator(12)],
        help_text="Responsive width in vw. Recommended: 4-6.",
    )
    fall_duration_seconds = models.PositiveSmallIntegerField(
        default=12,
        validators=[MinValueValidator(8), MaxValueValidator(60)],
        help_text="Seconds per fall. Recommended: 10-18 for a lively pace.",
    )
    delay_seconds = models.PositiveSmallIntegerField(
        default=0,
        validators=[MaxValueValidator(60)],
        help_text="Delay before the first fall. Stagger multiple items, e.g. 0, 4, and 8 seconds.",
    )
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'pk']
        verbose_name = 'Falling Christmas Decoration'
        verbose_name_plural = 'Falling Christmas Decorations'

    def __str__(self):
        return self.label or f'Decoration {self.order + 1}'


class Partner(models.Model):
    name = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='partners/')
    website = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.name

class Testimonial(models.Model):
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=100, help_text="e.g. Journalism Alumnus (2024)")
    photo = models.ImageField(upload_to='testimonials/')
    quote = models.TextField(help_text="Short quote for the card (approx 30 words)")
    full_story = RichTextUploadingField(help_text="The full detailed story (Notebook view)") # Uses CKEditor
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name    
# ... existing imports ...

class ContactDepartment(models.Model):
    name = models.CharField(max_length=100, help_text="e.g. Admissions, Students' Welfare")
    order = models.IntegerField(default=0, help_text="Order of display on the page")

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.name

class ContactPerson(models.Model):
    department = models.ForeignKey(ContactDepartment, on_delete=models.CASCADE, related_name='people')
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=100, help_text="e.g. 077... / 070...")
    email = models.EmailField()
    
    def __str__(self):
        return self.name    
    
    
class StudentLeader(models.Model):
    CABINET_YEARS = [
        ('2026', '2026/2027 Cabinet'),
        ('2025', '2025/2026 Cabinet'),
        ('2024', '2024/2025 Cabinet'),
    ]

    name = models.CharField(max_length=100)
    role = models.CharField(max_length=100, help_text="e.g. Guild President")
    photo = models.ImageField(upload_to='student_leaders/')
    cabinet_year = models.CharField(max_length=10, choices=CABINET_YEARS, default='2026')
    email = models.EmailField(blank=True, null=True, help_text="Optional: Official email (e.g. guild@ants.ac.ug)")
    order = models.IntegerField(default=0, help_text="1 for President, 2 for VP, etc.")

    class Meta:
        ordering = ['-cabinet_year', 'order'] # Show newest cabinet first, then by rank

    def __str__(self):
        return f"{self.name} - {self.role} ({self.cabinet_year})" 

class AlumniMember(models.Model):
    # Personal Info
    full_name = models.CharField(max_length=200)
    graduation_year = models.CharField(max_length=4, help_text="Year of Graduation")
    program = models.CharField(max_length=200, help_text="Course studied at ANTS")
    
    # Professional Info
    current_job = models.CharField(max_length=200, blank=True, help_text="Current Job Title")
    employer = models.CharField(max_length=200, blank=True, help_text="Company or Church Name")
    
    # Contact (Private for Admin, unless you want to show email publicly)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    
    # Public Profile
    photo = models.ImageField(upload_to='alumni_photos/', blank=True, null=True)
    testimonial = models.TextField(blank=True, help_text="A short message about their time at ANTS")
    
    # Approval Logic
    is_approved = models.BooleanField(default=False, verbose_name="Approve for Website")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.graduation_year})"       
    
    
class ServiceDepartment(models.Model):
    name = models.CharField(max_length=100, help_text="e.g. Finance Department, University Library")
    slug = models.SlugField(unique=True, help_text="URL friendly name (e.g. finance-department)")
    
    # The Head of Department (Link to Staff)
    head_of_dept = models.ForeignKey(StaffMember, on_delete=models.SET_NULL, null=True, blank=True, related_name="headed_services")
    head_title = models.CharField(max_length=100, default="Head of Department", help_text="e.g. University Bursar, Librarian")
    
    # Content Tabs
    introduction = RichTextUploadingField(help_text="Main description (Mandate)")
    duties = RichTextUploadingField(blank=True, help_text="Content for 'Duties & Responsibilities' tab")
    staff_content = RichTextUploadingField(blank=True, help_text="Content for 'Staff Members' tab (or list names manually)")
    contact_info = RichTextUploadingField(blank=True, help_text="Address, Email, Phone for this specific department")

    def __str__(self):
        return self.name   
    
    
class Sermon(models.Model):
    title = models.CharField(max_length=200)
    preacher = models.CharField(max_length=100, help_text="e.g. Rev. Victor Jung")
    date_preached = models.DateField()
    youtube_link = models.URLField(help_text="Paste the full YouTube link here")
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='sermon_thumbnails/', blank=True, null=True, help_text="Upload a cover photo to display on the Homepage Slider")
    show_on_slider = models.BooleanField(default=False, verbose_name="Show on Homepage Slider")
    
    class Meta:
        ordering = ['-date_preached']

    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        """Strip whitespace from youtube_link before saving"""
        if self.youtube_link:
            self.youtube_link = self.youtube_link.strip()
        super().save(*args, **kwargs)

    def get_video_id(self):
        """Extract YouTube video ID from various URL formats"""
        if not self.youtube_link:
            return ""
        
        # Strip any whitespace
        link = self.youtube_link.strip()
        
        # Try multiple patterns (in order of likelihood)
        patterns = [
            r'(?:youtube\.com\/watch\?v=)([0-9A-Za-z_-]{11})',  # Standard: youtube.com/watch?v=VIDEO_ID
            r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})',              # Short: youtu.be/VIDEO_ID
            r'(?:youtube\.com\/embed\/)([0-9A-Za-z_-]{11})',    # Embed: youtube.com/embed/VIDEO_ID
            r'(?:youtube\.com\/v\/)([0-9A-Za-z_-]{11})',        # Old: youtube.com/v/VIDEO_ID
            r'(?:youtube\.com\/shorts\/)([0-9A-Za-z_-]{11})',   # Shorts: youtube.com/shorts/VIDEO_ID
        ]
        
        for pattern in patterns:
            match = re.search(pattern, link)
            if match:
                return match.group(1)
        
        # If no pattern matches, return empty string
        return ""
    
    
# Optional: Add these models to your core/models.py if you want to track donations

from django.db import models
from django.utils import timezone

class DonationCategory(models.Model):
    """Categories for different types of donations"""
    CATEGORY_CHOICES = [
        ('SCHOLARSHIP', 'Student Scholarships'),
        ('INFRASTRUCTURE', 'Campus Development'),
        ('LIBRARY', 'Library & Resources'),
        ('GENERAL', 'General Operations'),
        ('OTHER', 'Other'),
    ]
    
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    category_type = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='GENERAL')
    description = models.TextField(blank=True)
    target_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, 
                                       help_text="Optional fundraising target")
    icon_class = models.CharField(max_length=50, default='fas fa-heart',
                                 help_text="FontAwesome icon class")
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0, help_text="Display order")
    
    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = "Donation Categories"
    
    def __str__(self):
        return self.name


class Donation(models.Model):
    """Track donations received"""
    PAYMENT_METHOD_CHOICES = [
        ('BANK', 'Bank Transfer'),
        ('MTN', 'MTN Mobile Money'),
        ('AIRTEL', 'Airtel Money'),
        ('CASH', 'Cash'),
        ('CHECK', 'Cheque'),
        ('OTHER', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending Confirmation'),
        ('CONFIRMED', 'Confirmed'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    # Donor Information
    donor_name = models.CharField(max_length=200)
    donor_email = models.EmailField(blank=True)
    donor_phone = models.CharField(max_length=20, blank=True)
    is_anonymous = models.BooleanField(default=False, help_text="Hide donor name publicly")
    
    # Donation Details
    category = models.ForeignKey(DonationCategory, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='UGX')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    transaction_reference = models.CharField(max_length=100, blank=True, 
                                            help_text="Bank reference or mobile money transaction ID")
    
    # Purpose & Notes
    purpose = models.CharField(max_length=255, blank=True, 
                              help_text="Specific purpose if different from category")
    notes = models.TextField(blank=True, help_text="Internal notes")
    donor_message = models.TextField(blank=True, help_text="Message from donor")
    
    # Status & Tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    date_received = models.DateField(default=timezone.now)
    date_confirmed = models.DateField(null=True, blank=True)
    receipt_issued = models.BooleanField(default=False)
    receipt_number = models.CharField(max_length=50, blank=True, unique=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_received', '-created_at']
    
    def __str__(self):
        return f"{self.donor_name} - {self.currency} {self.amount:,.0f} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        # Auto-generate receipt number if confirmed and not already issued
        if self.status == 'CONFIRMED' and not self.receipt_number:
            from datetime import datetime
            year = datetime.now().year
            count = Donation.objects.filter(
                receipt_number__startswith=f'ANTS-{year}'
            ).count() + 1
            self.receipt_number = f'ANTS-{year}-{count:05d}'
        
        super().save(*args, **kwargs)


class DonationTestimonial(models.Model):
    """Testimonials from donors about their giving experience"""
    name = models.CharField(max_length=200)
    title = models.CharField(max_length=200, blank=True, 
                            help_text="e.g., 'Ministry Partner since 2015'")
    photo = models.ImageField(upload_to='testimonials/donors/', blank=True)
    quote = models.TextField(help_text="The testimonial text")
    donation_relationship = models.CharField(max_length=255, blank=True,
                                           help_text="e.g., 'Scholarship Sponsor', 'Monthly Partner'")
    is_featured = models.BooleanField(default=False, help_text="Show on donations page")
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', '-created_at']
        verbose_name_plural = "Donor Testimonials"
    
    def __str__(self):
        return f"{self.name} - {self.title}"


class DonationImpactStory(models.Model):
    """Stories showing the impact of donations"""
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    featured_image = models.ImageField(upload_to='impact_stories/')
    summary = models.TextField(help_text="Brief summary for cards")
    full_story = models.TextField(help_text="Complete story")
    category = models.ForeignKey(DonationCategory, on_delete=models.SET_NULL, 
                                null=True, blank=True)
    
    # Student or beneficiary details (optional)
    beneficiary_name = models.CharField(max_length=200, blank=True)
    beneficiary_photo = models.ImageField(upload_to='impact_stories/beneficiaries/', blank=True)
    
    is_published = models.BooleanField(default=True)
    publish_date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-publish_date']
        verbose_name_plural = "Impact Stories"
    
    def __str__(self):
        return self.title    
# 1. Update OutreachProgram
class OutreachProgram(models.Model):
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to='outreach/', verbose_name="Cover Image")
    description = RichTextUploadingField()
    location = models.CharField(max_length=200)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    
    # NEW: Checkbox for Homepage
    show_on_slider = models.BooleanField(default=False, verbose_name="Show on Homepage Slider")
    
    def __str__(self):
        return self.title

# 2. NEW: Outreach Gallery Model (Multiple Photos)
class OutreachImage(models.Model):
    program = models.ForeignKey(OutreachProgram, on_delete=models.CASCADE, related_name='gallery_images')
    image = models.ImageField(upload_to='outreach_gallery/')
    
    def __str__(self):
        return f"Image for {self.program.title}"    
class FeeStructure(models.Model):
    program_name = models.CharField(max_length=200)
    tuition_per_semester = models.DecimalField(max_digits=12, decimal_places=0)
    functional_fees = models.DecimalField(max_digits=12, decimal_places=0)
    academic_year = models.CharField(max_length=20, default="2026")
    order = models.PositiveIntegerField(default=0, help_text="Display order")

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.program_name

    @property
    def total(self):
        return self.tuition_per_semester + self.functional_fees     

class ChapelEvent(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    time = models.CharField(max_length=100, blank=True, help_text="e.g. 6:00 AM – 11:00 PM")
    icon = models.CharField(max_length=50, blank=True, help_text="FontAwesome class e.g. fas fa-cross")
    # ADD THIS ↓
    image = models.ImageField(upload_to='chapel_events/', blank=True, null=True,
                              help_text="Banner image for slider and events page")
    is_featured = models.BooleanField(default=False, help_text="Show in featured event timeline")
    show_on_slider = models.BooleanField(default=False, help_text="Feature on homepage slider")

    class Meta:
        ordering = ['date']

    def __str__(self):
        return f"{self.title} ({self.date})"      
class ChapelPreacher(models.Model):
    SERVICE_CHOICES = [
        ('chapel', 'Chapel Service (Mon-Fri)'),
        ('friday_prayer', 'Friday Evening Prayer'),
        ('sunday_worship', 'Sunday Worship Service'),
    ]
    DAY_CHOICES = [
        ('Mon','Monday'),('Tue','Tuesday'),('Wed','Wednesday'),
        ('Thu','Thursday'),('Fri','Friday'),('Sun','Sunday'),
    ]
    service_type = models.CharField(max_length=20, choices=SERVICE_CHOICES)
    day = models.CharField(max_length=3, choices=DAY_CHOICES, blank=True)
    preacher_name = models.CharField(max_length=100)
    role = models.CharField(max_length=100, blank=True, help_text="e.g. Presider, Preacher, Worship Leader")
    week_of = models.DateField(help_text="Monday of the week this applies to")

    class Meta:
        ordering = ['week_of', 'service_type', 'day']

    def __str__(self):
        return f"{self.get_service_type_display()} — {self.preacher_name}"  
    
class Notice(models.Model):
 
    CATEGORY_CHOICES = [
        ('academic',   'Academic'),
        ('admissions', 'Admissions'),
        ('chapel',     'Chapel'),
        ('jobs',       'Job Opportunities'),
        ('finance',    'Finance'),
        ('staff',      'Staff'),
        ('general',    'General'),
    ]
 
    TARGET_CHOICES = [
        ('all',      'Everyone'),
        ('students', 'Students'),
        ('staff',    'Staff'),
        ('public',   'Public'),
    ]
 
    title           = models.CharField(max_length=255)
    slug            = models.SlugField(max_length=255, unique=True, blank=True)
    content         = RichTextUploadingField(help_text="Full body of the notice.")
    category        = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='general')
    target_audience = models.CharField(max_length=20, choices=TARGET_CHOICES, default='all',
                                       help_text="Who this notice is directed at.")
    attachment      = models.FileField(upload_to='notice_attachments/', blank=True, null=True,
                                       help_text="Optional PDF or document.")
    date_posted     = models.DateTimeField(default=timezone.now)
    is_published    = models.BooleanField(default=True,
                                          help_text="Uncheck to hide from the website.")
    is_pinned       = models.BooleanField(default=False,
                                          help_text="Pinned notices always appear at the top.")
 
    class Meta:
        ordering = ['-is_pinned', '-date_posted']
        verbose_name = 'Notice'
        verbose_name_plural = 'Notices'
 
    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'notice'
            if base_slug.isdigit():
                base_slug = f'notice-{base_slug}'
            self.slug = base_slug
            suffix = 2
            while type(self).objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f'{base_slug}-{suffix}'
                suffix += 1
        super().save(*args, **kwargs)
 
    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('notice_detail', kwargs={'slug': self.slug})

# ============================================================
# PopupBanner — controls the site-wide popup from Admin
# ============================================================
class PopupBanner(models.Model):
    THEME_CHOICES = [
        ('admissions', 'Admissions'),
        ('event',      'Event'),
        ('notice',     'General Notice'),
        ('graduation', 'Graduation'),
    ]

    title       = models.CharField(max_length=200, help_text="Bold headline e.g. 'Admissions Now Open'")
    subtitle    = models.CharField(max_length=300, blank=True, help_text="Smaller line below the headline")
    body_text   = models.TextField(blank=True, help_text="Short paragraph (1–2 sentences)")
    theme       = models.CharField(max_length=20, choices=THEME_CHOICES, default='admissions')
    image       = models.ImageField(upload_to='popup_banners/', blank=True, null=True,
                                    help_text="Optional photo — shown on the left side of the popup (portrait/square works best, e.g. a graduate photo)")
    cta_text    = models.CharField(max_length=50, default="Apply Now", help_text="Button label")
    cta_url     = models.URLField(default="https://admissions.ants.ac.ug", help_text="Button link")
    footer_note = models.CharField(max_length=200, blank=True, help_text="Gold bar text e.g. 'Deadline: 30th June 2026'")
    is_active   = models.BooleanField(default=False, help_text="Enable this popup; it will only show inside its scheduled window.")
    starts_at   = models.DateTimeField(null=True, blank=True, help_text="Optional: show from this date and time.")
    ends_at     = models.DateTimeField(null=True, blank=True, help_text="Optional: stop showing after this date and time.")

    def clean(self):
        super().clean()
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({'ends_at': 'End time must be later than start time.'})

    class Meta:
        verbose_name = 'Popup Banner'
        verbose_name_plural = 'Popup Banners'

    def __str__(self):
        status = '✅ ACTIVE' if self.is_active else '⬜ inactive'
        return f"[{status}] {self.title}"