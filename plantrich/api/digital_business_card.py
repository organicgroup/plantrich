import json
# from io import BytesIO

# import frappe
# import qrcode
# from frappe.utils.file_manager import save_file


# DOCTYPE = "Digital Business Card"

# EDITABLE_FIELDS = [
#     "full_name",
#     "designation",
#     "department",
#     "profile_photo",
#     "company",
#     "email",
#     "mobile_number",
#     "alternatenumber",
#     "office_phone",
#     "website",
#     "office_address",
#     "google_map_link",
#     "linkedin",
#     "instagram",
#     "facebook",
#     "twitter",
#     "whatsapp",
# ]

# CARD_FIELDS = EDITABLE_FIELDS + ["qr_code"]


# # =========================================================
# # REQUEST HELPERS
# # =========================================================

# def get_payload():
#     """Read JSON or form data from the API request."""

#     payload = frappe.request.get_json(silent=True) or {}

#     if not isinstance(payload, dict):
#         payload = {}

#     if not payload:
#         payload = dict(frappe.form_dict)

#     return payload


# def get_request_data():
#     """Read device ID and card data from the API request."""

#     payload = get_payload()

#     device_id = payload.get("device_id")
#     data = payload.get("data") or {}

#     if isinstance(data, str):
#         try:
#             data = json.loads(data)
#         except json.JSONDecodeError:
#             frappe.throw("Invalid JSON in data parameter.")

#     if not isinstance(data, dict):
#         frappe.throw("The data parameter must be a JSON object.")

#     if not device_id:
#         frappe.throw("Device ID is required.")

#     device_id = str(device_id).strip()

#     if not device_id:
#         frappe.throw("Device ID cannot be empty.")

#     if len(device_id) > 140:
#         frappe.throw("Device ID cannot exceed 140 characters.")

#     return device_id, data


# def get_card_response(doc):
#     """Return the business card fields for the frontend."""

#     result = {
#         "name": doc.name,
#     }

#     for field in CARD_FIELDS:
#         result[field] = doc.get(field)

#     return result


# # =========================================================
# # QR CODE GENERATION
# # =========================================================

# def generate_qr_code(doc, method=None):
#     """
#     Generate a QR code PNG and attach it to the Digital Business Card.

#     Compatible with Frappe document hooks such as after_insert.
#     """

#     # Check the current document
#     if doc.qr_code:
#         return doc.qr_code

#     # Check database to prevent duplicate QR generation
#     existing_qr = frappe.db.get_value(
#         DOCTYPE,
#         doc.name,
#         "qr_code",
#     )

#     if existing_qr:
#         doc.qr_code = existing_qr
#         return existing_qr

#     # Unique QR content for this card
#     qr_content = doc.name

#     qr = qrcode.QRCode(
#         version=None,
#         error_correction=qrcode.constants.ERROR_CORRECT_H,
#         box_size=10,
#         border=4,
#     )

#     qr.add_data(qr_content)
#     qr.make(fit=True)

#     image = qr.make_image(
#         fill_color="black",
#         back_color="white",
#     )

#     image_buffer = BytesIO()
#     image.save(image_buffer, format="PNG")

#     image_content = image_buffer.getvalue()

#     file_doc = save_file(
#         fname=f"Business-Card-QR-{doc.name}.png",
#         content=image_content,
#         dt=DOCTYPE,
#         dn=doc.name,
#         is_private=0,
#     )

#     # Update the QR Code field in the database
#     doc.db_set(
#         "qr_code",
#         file_doc.file_url,
#         update_modified=False,
#     )

#     doc.qr_code = file_doc.file_url

#     return file_doc.file_url


# # =========================================================
# # CREATE CARD
# # =========================================================

# @frappe.whitelist(allow_guest=True)
# def create_card():
#     """
#     Create a new business card.

#     Multiple cards are allowed for the same device ID.
#     """

#     device_id, data = get_request_data()

#     doc = frappe.new_doc(DOCTYPE)

#     doc.device_id = device_id

#     for field in EDITABLE_FIELDS:
#         if field in data:
#             doc.set(field, data[field])

#     doc.insert(ignore_permissions=True)

#     # Generate QR if after_insert hook hasn't generated it
#     if not doc.qr_code:
#         generate_qr_code(doc)

#     doc.reload()

#     return {
#         "success": True,
#         "created": True,
#         "message": "Business card created successfully.",
#         "card": get_card_response(doc),
#     }


# # =========================================================
# # GET ALL CARDS
# # =========================================================

# @frappe.whitelist(allow_guest=True)
# def get_my_cards(device_id=None):
#     """
#     Retrieve all business cards belonging to a device.
#     """

#     device_id = device_id or frappe.form_dict.get("device_id")

#     if not device_id:
#         frappe.throw("Device ID is required.")

#     device_id = str(device_id).strip()

#     if len(device_id) > 140:
#         frappe.throw("Device ID cannot exceed 140 characters.")

#     cards = frappe.get_all(
#         DOCTYPE,
#         filters={
#             "device_id": device_id,
#         },
#         fields=["name"],
#         order_by="creation desc",
#     )

#     result = []

#     for card in cards:
#         doc = frappe.get_doc(DOCTYPE, card.name)

#         # Generate QR code if missing
#         if not doc.qr_code:
#             generate_qr_code(doc)
#             doc.reload()

#         result.append(get_card_response(doc))

#     return {
#         "success": True,
#         "count": len(result),
#         "cards": result,
#     }


# # =========================================================
# # GET SINGLE CARD
# # =========================================================

# @frappe.whitelist(allow_guest=True)
# def get_card(device_id=None, card_name=None):
#     """
#     Retrieve one business card belonging to a device.
#     """

#     payload = get_payload()

#     device_id = device_id or payload.get("device_id")
#     card_name = card_name or payload.get("card_name")

#     if not device_id:
#         frappe.throw("Device ID is required.")

#     if not card_name:
#         frappe.throw("Card name is required.")

#     device_id = str(device_id).strip()
#     card_name = str(card_name).strip()

#     card_doc_name = frappe.db.get_value(
#         DOCTYPE,
#         {
#             "name": card_name,
#             "device_id": device_id,
#         },
#         "name",
#     )

#     if not card_doc_name:
#         return {
#             "success": True,
#             "exists": False,
#             "message": "Business card not found.",
#             "card": None,
#         }

#     doc = frappe.get_doc(DOCTYPE, card_doc_name)

#     # Generate QR code if missing
#     if not doc.qr_code:
#         generate_qr_code(doc)
#         doc.reload()

#     return {
#         "success": True,
#         "exists": True,
#         "card": get_card_response(doc),
#     }


# # =========================================================
# # UPDATE CARD
# # =========================================================

# @frappe.whitelist(allow_guest=True)
# def update_card():
#     """
#     Update a specific business card belonging to a device.

#     Requires:
#         device_id
#         card_name
#         data
#     """

#     payload = get_payload()

#     device_id = payload.get("device_id")
#     card_name = payload.get("card_name")
#     data = payload.get("data") or {}

#     if isinstance(data, str):
#         try:
#             data = json.loads(data)
#         except json.JSONDecodeError:
#             frappe.throw("Invalid JSON in data parameter.")

#     if not isinstance(data, dict):
#         frappe.throw("The data parameter must be a JSON object.")

#     if not device_id:
#         frappe.throw("Device ID is required.")

#     if not card_name:
#         frappe.throw("Card name is required.")

#     device_id = str(device_id).strip()
#     card_name = str(card_name).strip()

#     if len(device_id) > 140:
#         frappe.throw("Device ID cannot exceed 140 characters.")

#     # Verify that the selected card belongs to this device
#     card_doc_name = frappe.db.get_value(
#         DOCTYPE,
#         {
#             "name": card_name,
#             "device_id": device_id,
#         },
#         "name",
#     )

#     if not card_doc_name:
#         frappe.throw(
#             "Business card not found or you do not have permission to edit it."
#         )

#     doc = frappe.get_doc(DOCTYPE, card_doc_name)

#     # Update only permitted fields
#     for field in EDITABLE_FIELDS:
#         if field in data:
#             doc.set(field, data[field])

#     doc.save(ignore_permissions=True)

#     doc.reload()

#     return {
#         "success": True,
#         "message": "Business card updated successfully.",
#         "card": get_card_response(doc),
#     }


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
