"""
Orders models for Ambertek Export
"""
from django.db import models
from django.utils import timezone
from datetime import datetime
import uuid
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator


class Order(models.Model):
    """
    Order model for customer purchases
    Supports both authenticated users and guest checkout
    """
    
    # Status Choices
    ORDER_STATUS = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('confirmed', 'Confirmed'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    
    # Payment Method Choices
    PAYMENT_METHODS = [
        ('cod', 'Cash on Delivery'),
        ('mobile', 'Mobile Money'),
        ('bank', 'Bank Transfer'),
    ]
    
    # ====================
    # Order Identification
    # ====================
    order_number = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        verbose_name='Order Number'
    )
    
    # ====================
    # Customer Information
    # ====================
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,  # Changed from CASCADE
        related_name='orders',
        null=True,      # Allow NULL for guest orders
        blank=True,     # Allow blank in forms/admin
        verbose_name='Registered User',
        help_text='Leave blank for guest checkout'
    )
    
    customer_name = models.CharField(
        max_length=100,
        verbose_name='Full Name'
    )
    
    customer_email = models.EmailField(
        default='',  # Default empty string for existing null values
        verbose_name='Email Address'
    )
    
    customer_phone = models.CharField(
        max_length=20,
        verbose_name='Phone Number'
    )
    
    customer_address = models.TextField(
        verbose_name='Delivery Address'
    )
    
    customer_city = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='City'
    )
    
    customer_region = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Region/State'
    )
    
    # ====================
    # Financial Information
    # ====================
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Total Amount'
    )
    
    payment_method = models.CharField(
        max_length=50,
        choices=PAYMENT_METHODS,
        default='cod',
        verbose_name='Payment Method'
    )
    
    payment_status = models.BooleanField(
        default=False,
        verbose_name='Payment Completed'
    )
    
    # ====================
    # Order Status & Dates
    # ====================
    status = models.CharField(
        max_length=20,
        choices=ORDER_STATUS,
        default='pending',
        verbose_name='Order Status'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created Date'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Last Updated'
    )
    
    estimated_delivery = models.DateField(
        null=True,
        blank=True,
        verbose_name='Estimated Delivery Date'
    )
    
    # ====================
    # Email Notifications
    # ====================
    confirmation_email_sent = models.BooleanField(
        default=False,
        verbose_name='Confirmation Email Sent'
    )
    
    confirmation_email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Confirmation Email Sent At'
    )
    
    admin_email_sent = models.BooleanField(
        default=False,
        verbose_name='Admin Notification Sent'
    )
    
    admin_email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Admin Notification Sent At'
    )
    
    # ====================
    # SMS/WhatsApp Notifications
    # ====================
    sms_sent = models.BooleanField(
        default=False,
        verbose_name='SMS Sent'
    )
    
    whatsapp_sent = models.BooleanField(
        default=False,
        verbose_name='WhatsApp Message Sent'
    )
    
    customer_notified = models.BooleanField(
        default=False,
        verbose_name='Customer Notified'
    )
    
    admin_notified = models.BooleanField(
        default=False,
        verbose_name='Admin Notified'
    )
    
    # ====================
    # Additional Information
    # ====================
    notes = models.TextField(
        blank=True,
        verbose_name='Internal Notes'
    )
    
    # ====================
    # Meta Information
    # ====================
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
        indexes = [
            models.Index(fields=['order_number']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['customer_email']),
        ]
    
    # ====================
    # String Representation
    # ====================
    def __str__(self):
        return f"Order #{self.order_number} - {self.customer_name}"
    
    # ====================
    # Model Methods
    # ====================
    def save(self, *args, **kwargs):
        """Generate order number if not provided"""
        if not self.order_number:
            date_str = datetime.now().strftime('%Y%m%d')
            random_str = str(uuid.uuid4())[:4].upper()
            self.order_number = f"ORD-{date_str}-{random_str}"
        
        # Set customer city/region from address if not provided
        if not self.customer_city and ',' in self.customer_address:
            self.customer_city = self.customer_address.split(',')[-1].strip()
        
        super().save(*args, **kwargs)
    
    def get_payment_method_display(self):
        """Get human-readable payment method"""
        for code, name in self.PAYMENT_METHODS:
            if code == self.payment_method:
                return name
        return self.payment_method
    
    # ====================
    # Properties
    # ====================
    @property
    def formatted_created_at(self):
        """Return formatted creation date"""
        return self.created_at.strftime('%Y-%m-%d %H:%M')
    
    @property
    def is_paid(self):
        """Check if order is paid"""
        return self.payment_status
    
    @property
    def can_be_cancelled(self):
        """Check if order can be cancelled"""
        return self.status in ['pending', 'processing']
    
    @property
    def is_guest_order(self):
        """Check if this is a guest order"""
        return self.user is None
    
    @property
    def display_user(self):
        """Get display name for the user (or Guest)"""
        if self.user:
            return self.user.get_full_name() or self.user.username
        return "Guest Customer"
    
    @property
    def formatted_total_amount(self):
        """Return formatted total amount"""
        return f"${self.total_amount:,.2f}"


class OrderItem(models.Model):
    """
    Individual items within an order
    """
    order = models.ForeignKey(
        Order,
        related_name='items',
        on_delete=models.CASCADE,
        verbose_name='Order'
    )
    
    product_id = models.IntegerField(
        verbose_name='Product ID'
    )
    
    product_name = models.CharField(
        max_length=200,
        verbose_name='Product Name'
    )
    
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name='Quantity'
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Unit Price'
    )
    
    # ====================
    # Meta Information
    # ====================
    class Meta:
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'
        ordering = ['id']
        indexes = [
            models.Index(fields=['order', 'product_id']),
        ]
    
    # ====================
    # String Representation
    # ====================
    def __str__(self):
        return f"{self.product_name} x {self.quantity}"
    
    # ====================
    # Properties
    # ====================
    @property
    def item_total(self):
        """Calculate total price for this item"""
        return self.price * self.quantity
    
    @property
    def total(self):
        """Alias for item_total (for template compatibility)"""
        return self.item_total
    
    @property
    def formatted_price(self):
        """Return formatted price"""
        return f"${self.price:.2f}"
    
    @property
    def formatted_item_total(self):
        """Return formatted item total"""
        return f"${self.item_total:.2f}"