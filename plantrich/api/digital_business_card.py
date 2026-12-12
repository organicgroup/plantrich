import json
from io import BytesIO

import hashlib
from urllib.parse import urlencode
import frappe
import qrcode
import base64
import re
import uuid
from frappe.utils.file_manager import save_file


DOCTYPE = "Digital Business Card"

EDITABLE_FIELDS = [
    "full_name",
    "designation",
    "department",
    "profile_photo",
    "company",
    "email",
    "mobile_number",
    "alternatenumber",
    "office_phone",
    "website",
    "office_address",
    "google_map_link",
    "linkedin",
    "instagram",
    "facebook",
    "twitter",
    "whatsapp",
]

CARD_FIELDS =   ["alternatenumber",
    "office_phone",
    "website",
    "office_address",
    "google_map_link",
    "linkedin",
    "instagram",
    "facebook",
    "twitter",
    "whatsapp",
]

CARD_FIELDS = EDITABLE_FIELDS + ["qr_code"]


def get_request_data():
    """Read JSON or form data from the API request."""
    payload = frappe.request.get_json(silent=True) or {}

    if not isinstance(payload, dict):
        payload = {}

    if not payload:
        payload = dict(frappe.form_dict)

    device_id = payload.get("device_id")
    data = payload.get("data") or {}

    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError:
            frappe.throw("Invalid JSON in data parameter.")

    if not isinstance(data, dict):
        frappe.throw("The data parameter must be a JSON object.")

    if not device_id:
        frappe.throw("Device ID is required.")

    device_id = str(device_id).strip()

    if len(device_id) > 140:
        frappe.throw("Device ID cannot exceed 140 characters.")

    return device_id, data


def get_card_response(doc):
    """Return the business card fields for the frontend."""
    result = {
        "name": doc.name,
    }

    for field in CARD_FIELDS:
        result[field] = doc.get(field)

    return result


def generate_qr_code(doc, method=None):
   """Generate a QR image containing the public business card URL."""


   query = urlencode({"name": doc.name})


   card_url = (
       "https://faircodelab.frappe.cloud/business-card/"
       f"?{query}"
   )


   # Use the URL to identify the current QR image.
   # Existing document-name-only QR images will be replaced on save.
   url_hash = hashlib.sha256(
       card_url.encode("utf-8")
   ).hexdigest()[:16]


   filename = f"Business-Card-QR-{doc.name}-{url_hash}.png"


   existing_file = frappe.db.get_value(
       "File",
       {
           "attached_to_doctype": doc.doctype,
           "attached_to_name": doc.name,
           "file_name": filename,
           "is_private": 0,
       },
       "file_url",
   )


   if existing_file:
       if doc.qr_code != existing_file:
           doc.db_set(
               "qr_code",
               existing_file,
               update_modified=False,
           )


       return existing_file


   qr = qrcode.QRCode(
       version=None,
       error_correction=qrcode.constants.ERROR_CORRECT_H,
       box_size=10,
       border=4,
   )


   qr.add_data(card_url)
   qr.make(fit=True)


   image = qr.make_image(
       fill_color="black",
       back_color="white",
   )


   image_buffer = BytesIO()
   image.save(image_buffer, format="PNG")


   file_doc = save_file(
       fname=filename,
       content=image_buffer.getvalue(),
       dt=doc.doctype,
       dn=doc.name,
       is_private=0,
   )


   doc.db_set(
       "qr_code",
       file_doc.file_url,
       update_modified=False,
   )


   return file_doc.file_url




def set_card_published(doc, method=None):
   doc.published = 1





def find_card_by_device(device_id):
    """Find the card belonging to this device."""
    card_name = frappe.db.get_value(
        DOCTYPE,
        {"device_id": device_id},
        "name",
    )

    if card_name:
        return frappe.get_doc(DOCTYPE, card_name)

    return None


@frappe.whitelist(allow_guest=True)
def create_card():
    """
    Create a business card for a device.
    If the device already has a card, return the existing card.
    """

    device_id, data = get_request_data()

    existing_card = find_card_by_device(device_id)

    if existing_card:
        # Also repair the QR image if an existing card has no QR.
        if not existing_card.qr_code:
            generate_qr_code(existing_card)
            existing_card.reload()

        return {
            "success": True,
            "created": False,
            "message": "Business card already exists.",
            "card": get_card_response(existing_card),
        }

    doc = frappe.new_doc(DOCTYPE)
    doc.device_id = device_id

    for field in EDITABLE_FIELDS:
        if field in data:
            doc.set(field, data[field])

    doc.insert(ignore_permissions=True)

    # Generate and attach QR image after the document has a name.
    doc.reload()

    return {
        "success": True,
        "created": True,
        "message": "Business card created successfully.",
        "card": get_card_response(doc),
    }


@frappe.whitelist(allow_guest=True)
def get_my_card(device_id=None):
    """Retrieve the business card belonging to a device."""

    device_id = device_id or frappe.form_dict.get("device_id")

    if not device_id:
        frappe.throw("Device ID is required.")

    doc = find_card_by_device(str(device_id).strip())

    if not doc:
        return {
            "success": True,
            "exists": False,
            "message": "No business card found for this device.",
            "card": None,
        }

    return {
        "success": True,
        "exists": True,
        "card": get_card_response(doc),
    }


@frappe.whitelist(allow_guest=True)
def update_card():
    """Update an existing business card using its device ID."""

    device_id, data = get_request_data()

    doc = find_card_by_device(device_id)

    if not doc:
        frappe.throw("No business card found for this device.")

    for field in EDITABLE_FIELDS:
        if field in data:
            doc.set(field, data[field])

    doc.save(ignore_permissions=True)

    # QR is not regenerated because the document name remains unchanged.
    doc.reload()

    return {
        "success": True,
        "message": "Business card updated successfully.",
        "card": get_card_response(doc),
    }


@frappe.whitelist(allow_guest=True)
def get_card_by_qr():
    """
    Retrieve complete business card details using the QR code.
    This API can be accessed by anyone scanning the QR code.
    """

    card_id = (
        frappe.form_dict.get("card_id")
        or frappe.form_dict.get("name")
    )

    # Also support JSON request body
    if not card_id:
        payload = frappe.request.get_json(silent=True) or {}
        card_id = payload.get("card_id") or payload.get("name")

    if not card_id:
        frappe.throw("Card ID is required.")

    card_id = str(card_id).strip()

    doc = frappe.get_doc(DOCTYPE, card_id) if frappe.db.exists(
        DOCTYPE, card_id
    ) else None

    if not doc:
        return {
            "success": False,
            "exists": False,
            "message": "Business card not found.",
            "card": None,
        }

    return {
        "success": True,
        "exists": True,
        "message": "Business card retrieved successfully.",
        "card": get_card_response(doc),
    }


@frappe.whitelist(allow_guest=True)
def upload_card_image():
    """
    Upload a profile image for a digital business card.
    Identifies the card using device_id.
    """

    device_id = (
        frappe.form_dict.get("device_id")
    )

    if not device_id:
        payload = frappe.request.get_json(silent=True) or {}
        device_id = payload.get("device_id")

    if not device_id:
        frappe.throw("Device ID is required.")

    device_id = str(device_id).strip()

    if len(device_id) > 140:
        frappe.throw("Device ID cannot exceed 140 characters.")

    # Find business card
    doc = find_card_by_device(device_id)

    if not doc:
        frappe.throw("No business card found for this device.")

    # Get uploaded file
    if "file" not in frappe.request.files:
        frappe.throw("Please upload an image.")

    uploaded_file = frappe.request.files["file"]

    # Validate extension
    allowed_extensions = ["jpg", "jpeg", "png", "webp"]

    extension = uploaded_file.filename.rsplit(".", 1)[-1].lower()

    if extension not in allowed_extensions:
        frappe.throw("Only JPG, JPEG, PNG and WEBP images are allowed.")

    # Validate MIME type
    allowed_mime_types = [
        "image/jpeg",
        "image/png",
        "image/webp",
    ]

    if uploaded_file.mimetype not in allowed_mime_types:
        frappe.throw("Invalid image type.")

    # Validate file size (5 MB)
    file_content = uploaded_file.read()

    if len(file_content) > 5 * 1024 * 1024:
        frappe.throw("Image size cannot exceed 5 MB.")

    if not file_content:
        frappe.throw("Uploaded image is empty.")

    # Generate unique filename
    filename = f"Business-Card-{doc.name}-{uuid.uuid4().hex[:8]}.{extension}"

    # Save image as public file
    file_doc = save_file(
        fname=filename,
        content=file_content,
        dt=doc.doctype,
        dn=doc.name,
        is_private=0,
    )

    # Update profile photo
    doc.db_set(
        "profile_photo",
        file_doc.file_url,
        update_modified=True,
    )

    return {
        "success": True,
        "message": "Profile image uploaded successfully.",
        "image_url": file_doc.file_url,
        "card_id": doc.name,
    }
 




# import json
# from io import BytesIO

# import frappe
# import qrcode

# from frappe import _
# from frappe.utils.file_manager import save_file


# DOCTYPE = "Digital Business Card"


# # All actual data fields from the Digital Business Card DocType.
# # Child tables are included as well.

# CARD_FIELDS = [
#     # Personal Information
#     "full_name",
#     "designation",
#     "department",
#     "professional_role",
#     "professional_profile",
#     "profile_photo",
#     "company",
#     "years_of_experience",
#     "skills_and_expertise",

#     # Contact Information
#     "email",
#     "mobile_number",
#     "alternatenumber",
#     "office_phone",
#     "whatsapp",
#     "office_address",
#     "google_map_link",

#     # Social Media
#     "linkedin",
#     "instagram",
#     "facebook",
#     "twitter",
#     "website",

#     # Farm / Estate Information
#     "farm_name",
#     "farm_area_ha",
#     "main_crops",
#     "farm_profile",
#     "latitude",
#     "longitude",
#     "farm_story",
#     "farm_specialities",

#     # Certifications - Child Table
#     "certifications",

#     # Processing Facility Information
#     "is_processor",
#     "factory_name",
#     "factory_latitude",
#     "factory_longitude",
#     "factory_profile_and_processing_capabilities",
#     "processing_capacity",

#     # Products - Child Table
#     "product_offerings",

#     # Attachments - Child Table
#     "attachments",

#     # Achievements
#     "professional_achievements",
#     "business_achievements",

#     # Digital Card Settings
#     "published",
#     "device_id",
# ]


# # These fields are managed by the backend.
# # Frontend cannot modify them.

# PROTECTED_FIELDS = [
#     "user",
#     "qr_code",
# ]


# # ---------------------------------------------------------
# # AUTHENTICATION
# # ---------------------------------------------------------

# def get_logged_user():
#     """Get the authenticated ERPNext user."""

#     user = frappe.session.user

#     if not user or user == "Guest":
#         frappe.throw(
#             _("Please log in to access your business cards."),
#             frappe.AuthenticationError
#         )

#     return user


# # ---------------------------------------------------------
# # JSON PARSING
# # ---------------------------------------------------------

# def parse_data(data):
#     """Convert incoming JSON into a dictionary."""

#     if isinstance(data, str):
#         try:
#             data = json.loads(data)
#         except (ValueError, TypeError):
#             frappe.throw(_("Invalid JSON data."))

#     if not isinstance(data, dict):
#         frappe.throw(_("Card data must be a JSON object."))

#     return data


# # ---------------------------------------------------------
# # CARD OWNERSHIP VALIDATION
# # ---------------------------------------------------------

# def get_card_document(card_name):
#     """
#     Get a card only if it belongs to the logged-in user.
#     """

#     user = get_logged_user()

#     if not card_name:
#         frappe.throw(_("Card name is required."))

#     if not frappe.db.exists(DOCTYPE, card_name):
#         frappe.throw(_("Business card not found."))

#     card = frappe.get_doc(DOCTYPE, card_name)

#     if card.user != user:
#         frappe.throw(
#             _("You are not authorized to access this business card."),
#             frappe.PermissionError
#         )

#     return card


# # ---------------------------------------------------------
# # CARD RESPONSE
# # ---------------------------------------------------------

# def get_card_details(card):
#     """
#     Return all card fields, including child table records.
#     """

#     result = {}

#     for field in CARD_FIELDS:
#         result[field] = card.get(field)

#     result["name"] = card.name
#     result["user"] = card.user
#     result["qr_code"] = card.qr_code

#     return result


# # ---------------------------------------------------------
# # QR CODE GENERATION
# # ---------------------------------------------------------

# def generate_qr_code(card):
#     """
#     Generate a QR code containing the unique card document name.
#     """

#     qr = qrcode.QRCode(
#         version=1,
#         error_correction=qrcode.constants.ERROR_CORRECT_H,
#         box_size=10,
#         border=4
#     )

#     qr.add_data(card.name)
#     qr.make(fit=True)

#     image = qr.make_image(
#         fill_color="black",
#         back_color="white"
#     )

#     image_buffer = BytesIO()
#     image.save(image_buffer, format="PNG")

#     image_content = image_buffer.getvalue()

#     file_doc = save_file(
#         fname=f"{card.name}_QR.png",
#         content=image_content,
#         dt=DOCTYPE,
#         dn=card.name,
#         is_private=1
#     )

#     card.qr_code = file_doc.file_url
#     card.save(ignore_permissions=True)

#     return file_doc.file_url


# # ---------------------------------------------------------
# # SET CARD FIELDS
# # ---------------------------------------------------------

# def set_card_fields(card, data):
#     """
#     Set permitted fields on the card.

#     Frappe automatically handles child tables through card.set().

#     Supported child tables:
#     - certifications
#     - product_offerings
#     - attachments
#     """

#     # Reject attempts to modify backend-managed fields.
#     protected = set(PROTECTED_FIELDS).intersection(data.keys())

#     if protected:
#         frappe.throw(
#             _("The following fields cannot be modified: {0}").format(
#                 ", ".join(sorted(protected))
#             )
#         )

#     for field in CARD_FIELDS:
#         if field in data:
#             card.set(field, data[field])


# # ---------------------------------------------------------
# # CREATE CARD
# # ---------------------------------------------------------

# @frappe.whitelist()
# def create_card(data):
#     """
#     Create a new business card for the logged-in user.

#     Supports:
#     - Personal and professional information
#     - Contact and social media information
#     - Farm information
#     - Processing facility information
#     - Certifications child table
#     - Product offerings child table
#     - Attachments child table
#     """

#     user = get_logged_user()

#     data = parse_data(data)

#     card = frappe.new_doc(DOCTYPE)

#     # Assign owner from authenticated session.
#     # Never trust frontend user value.

#     card.user = user

#     set_card_fields(card, data)

#     # Insert card.
#     card.insert(ignore_permissions=True)

#     # Generate QR code.
#     qr_code = generate_qr_code(card)

#     frappe.db.commit()

#     return {
#         "status": "success",
#         "message": "Business card created successfully.",
#         "card": get_card_details(card),
#         "qr_code": qr_code
#     }


# # ---------------------------------------------------------
# # FETCH ALL CARDS OF LOGGED-IN USER
# # ---------------------------------------------------------

# @frappe.whitelist()
# def get_my_cards():
#     """
#     Fetch all business cards belonging to the logged-in user.
#     """

#     user = get_logged_user()

#     card_names = frappe.get_all(
#         DOCTYPE,
#         filters={
#             "user": user
#         },
#         fields=["name"],
#         order_by="creation desc"
#     )

#     cards = []

#     for item in card_names:
#         card = frappe.get_doc(DOCTYPE, item.name)

#         cards.append(get_card_details(card))

#     return {
#         "status": "success",
#         "total_cards": len(cards),
#         "cards": cards
#     }


# # ---------------------------------------------------------
# # FETCH ONE CARD
# # ---------------------------------------------------------

# @frappe.whitelist()
# def get_card(card_name):
#     """
#     Fetch one specific card using its document name.
#     """

#     card = get_card_document(card_name)

#     return {
#         "status": "success",
#         "card": get_card_details(card)
#     }


# # ---------------------------------------------------------
# # FETCH CARD BY QR CODE
# # ---------------------------------------------------------

# @frappe.whitelist()
# def get_card_by_qr(card_name):
#     """
#     Fetch a card using the document name encoded in its QR code.

#     Only the owner of the card can access it.
#     """

#     card = get_card_document(card_name)

#     return {
#         "status": "success",
#         "card": get_card_details(card)
#     }


# # ---------------------------------------------------------
# # UPDATE CARD
# # ---------------------------------------------------------

# @frappe.whitelist()
# def update_card(card_name, data):
#     """
#     Update a specific card belonging to the logged-in user.

#     Supports updating all parent fields and child tables.

#     Child tables:
#     - certifications
#     - product_offerings
#     - attachments
#     """

#     user = get_logged_user()

#     card = get_card_document(card_name)

#     data = parse_data(data)

#     set_card_fields(card, data)

#     # Preserve ownership.
#     card.user = user

#     card.save(ignore_permissions=True)

#     frappe.db.commit()

#     return {
#         "status": "success",
#         "message": "Business card updated successfully.",
#         "card": get_card_details(card)
#     }


# # ---------------------------------------------------------
# # DELETE CARD
# # ---------------------------------------------------------

# @frappe.whitelist()
# def delete_card(card_name):
#     """
#     Delete a specific card belonging to the logged-in user.
#     """

#     card = get_card_document(card_name)

#     frappe.delete_doc(
#         DOCTYPE,
#         card.name,
#         ignore_permissions=True
#     )

#     frappe.db.commit()

#     return {
#         "status": "success",
#         "message": "Business card deleted successfully."
#     }
