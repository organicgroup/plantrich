/* ==========================================================
  DIGITAL BUSINESS CARD
  Frappe Dynamic Page
  Uses existing get_card_by_qr API
========================================================== */


(() => {
    "use strict";
 
 
    // CHANGE THIS if your API is located in another Frappe app.
    const API_METHOD =
        "plantrich.api.digital_business_card.get_card_by_qr";
 
 
    const params = new URLSearchParams(window.location.search);
    const cardName = params.get("name") || params.get("card_id");
 
 
    const getElement = (id) => document.getElementById(id);
 
 
    let currentCard = null;
    let vcardObjectUrl = null;
 
 
    /* ======================================================
       HELPER FUNCTIONS
    ====================================================== */
 
 
    function clean(value) {
        return value === null || value === undefined
            ? ""
            : String(value).trim();
    }
 
 
    function normalizeWebsite(value) {
        const website = clean(value);
 
 
        if (!website) return "";
 
 
        if (/^https?:\/\//i.test(website)) {
            return website;
        }
 
 
        return `https://${website}`;
    }
 
 
    function showError(message) {
        const loading = getElement("card-loading");
        const error = getElement("card-error");
        const card = getElement("business-card");
 
 
        if (loading) loading.hidden = true;
 
 
        if (error) {
            error.textContent = message;
            error.style.display = "block";
        }
 
 
        if (card) card.hidden = true;
 
 
        console.error("Digital Business Card:", message);
    }
 
 
    function showToast(message) {
        const toast = getElement("toast");
 
 
        if (!toast) {
            alert(message);
            return;
        }
 
 
        toast.textContent = message;
        toast.classList.add("visible");
 
 
        window.setTimeout(() => {
            toast.classList.remove("visible");
        }, 2600);
    }
 
 
    function setText(id, value) {
        const element = getElement(id);
 
 
        if (element) {
            element.textContent = clean(value);
        }
    }
 
 
    function setVisibility(id, visible) {
        const element = getElement(id);
 
 
        if (element) {
            element.hidden = !visible;
        }
    }
 
 
    /* ======================================================
       CONTACT ROWS
    ====================================================== */
 
 
    function setContactRow(rowId, valueId, value, href) {
        const row = getElement(rowId);
        const textElement = getElement(valueId);
 
 
        if (!row || !textElement) return;
 
 
        const text = clean(value);
 
 
        if (!text || !href) {
            row.hidden = true;
            return;
        }
 
 
        textElement.textContent = text;
        row.href = href;
        row.hidden = false;
    }
 
 
    /* ======================================================
       PROFILE PHOTO
    ====================================================== */
 
 
    function setProfilePhoto(card) {
        const image = getElement("profile-photo");
        const identity = getElement("identity-mark");
        const initial = getElement("initial-letter");
 
 
        if (!image || !identity || !initial) return;
 
 
        const fullName = clean(card.full_name);
 
 
        initial.textContent = (
            [...fullName][0] || "A"
        ).toUpperCase();
 
 
        const photo = clean(card.profile_photo);
 
 
        identity.classList.remove("has-photo");
 
 
        image.onerror = () => {
            identity.classList.remove("has-photo");
            image.removeAttribute("src");
        };
 
 
        if (photo) {
            image.src = photo;
            identity.classList.add("has-photo");
        } else {
            image.removeAttribute("src");
        }
    }
 
 
    /* ======================================================
       COMPANY BRANDING
       Company is displayed as TEXT, not a logo.
    ====================================================== */
 
 
    function setCompanyBranding(card) {
        const company = clean(card.company) || "Company";
 
 
        const brand = getElement("brand-company");
 
 
        if (brand) {
            brand.replaceChildren();
 
 
            brand.appendChild(
                document.createTextNode(company)
            );
 
 
            const dot = document.createElement("span");
            dot.className = "brand-dot";
            dot.textContent = ".";
 
 
            brand.appendChild(dot);
 
 
            brand.href = normalizeWebsite(card.website) || "#";
        }
 
 
        setText("brand-caption-company", company);
        setText("person-company", card.company);
 
 
        const dialogBrand = getElement("dialog-brand");
 
 
        if (dialogBrand) {
            dialogBrand.replaceChildren(
                document.createTextNode(company)
            );
 
 
            const dot = document.createElement("span");
            dot.textContent = ".";
 
 
            dialogBrand.appendChild(dot);
        }
    }
 
 
    /* ======================================================
       EMPLOYEE INFORMATION
    ====================================================== */
 
 
    function setEmployeeDetails(card) {
        const fullName = clean(card.full_name) || "Employee";
 
 
        const nameElement = getElement("person-name");
 
 
        if (nameElement) {
            nameElement.replaceChildren(
                document.createTextNode(fullName)
            );
 
 
            const dot = document.createElement("span");
            dot.textContent = ".";
 
 
            nameElement.appendChild(dot);
        }
 
 
        setText("person-designation", card.designation);
 
 
        setVisibility(
            "person-designation",
            !!clean(card.designation)
        );
 
 
        setVisibility(
            "person-company",
            !!clean(card.company)
        );
 
 
        document.title =
            `${fullName} | ${clean(card.company) || "Digital Business Card"}`;
    }
 
 
    /* ======================================================
       CONTACT INFORMATION
    ====================================================== */
 
 
    function setContactDetails(card) {
        const mobile = clean(card.mobile_number);
        const alternate = clean(card.alternatenumber);
        const officePhone = clean(card.office_phone);
        const email = clean(card.email);
        const website = clean(card.website);
        const address = clean(card.office_address);
 
 
        setContactRow(
            "phone-row",
            "phone-value",
            mobile,
            mobile
                ? `tel:${mobile.replace(/[^\d+]/g, "")}`
                : ""
        );
 
 
        setContactRow(
            "email-row",
            "email-value",
            email,
            email ? `mailto:${email}` : ""
        );
 
 
        setContactRow(
            "website-row",
            "website-value",
            website,
            normalizeWebsite(website)
        );
 
 
        setContactRow(
            "office-phone-row",
            "office-phone-value",
            officePhone,
            officePhone
                ? `tel:${officePhone.replace(/[^\d+]/g, "")}`
                : ""
        );
 
 
        const mapLink =
            clean(card.google_map_link) ||
            (
                address
                    ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(address)}`
                    : ""
            );
 
 
        setContactRow(
            "address-row",
            "address-value",
            address,
            mapLink
        );
 
 
        // WhatsApp
        const whatsapp = clean(card.whatsapp) || mobile;
        const whatsappNumber = whatsapp.replace(/\D/g, "");
 
 
        setContactRow(
            "whatsapp-row",
            "whatsapp-value",
            whatsapp,
            whatsappNumber
                ? `https://wa.me/${whatsappNumber}`
                : ""
        );
 
 
        // Alternate number is retained in the data.
        // Add an alternate-number HTML row if you want to display it.
        console.log("Alternate number:", alternate);
    }
 
 
    /* ======================================================
       QR CODE
    ====================================================== */
 
 
    function setQRCode(card) {
        const qr = clean(card.qr_code);
 
 
        const thumbnail = getElement("qr-thumbnail");
        const largeQR = getElement("qr-large");
 
 
        const qrButton = getElement("qr-button");
        const downloadQR = getElement("download-qr");
        const downloadQRDialog = getElement("download-qr-dialog");
 
 
        if (!qr) {
            setVisibility("qr-button", false);
            setVisibility("download-qr", false);
            return;
        }
 
 
        if (thumbnail) thumbnail.src = qr;
        if (largeQR) largeQR.src = qr;
 
 
        const filename = `Business-Card-QR-${card.name}.png`;
 
 
        if (downloadQR) {
            downloadQR.href = qr;
            downloadQR.download = filename;
            downloadQR.hidden = false;
        }
 
 
        if (downloadQRDialog) {
            downloadQRDialog.href = qr;
            downloadQRDialog.download = filename;
        }
 
 
        if (qrButton) qrButton.hidden = false;
    }
 
 
    /* ======================================================
       SOCIAL MEDIA LINKS
    ====================================================== */
 
 
    function setSocialLinks(card) {
        const container = getElement("social-links");
 
 
        if (!container) return;
 
 
        container.replaceChildren();
 
 
        const socials = [
            ["LinkedIn", card.linkedin],
            ["Instagram", card.instagram],
            ["Facebook", card.facebook],
            ["Twitter", card.twitter]
        ];
 
 
        socials.forEach(([label, value]) => {
            const url = normalizeWebsite(value);
 
 
            if (!url) return;
 
 
            const link = document.createElement("a");
 
 
            link.href = url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = label;
 
 
            container.appendChild(link);
        });
    }
 
 
    /* ======================================================
       SAVE CONTACT - VCARD
    ====================================================== */
 
 
    function createVCard(card) {
        const escapeVCard = (value) => {
            return clean(value)
                .replace(/\\/g, "\\\\")
                .replace(/\n/g, "\\n")
                .replace(/,/g, "\\,")
                .replace(/;/g, "\\;");
        };
 
 
        const lines = [
            "BEGIN:VCARD",
            "VERSION:3.0",
            `FN:${escapeVCard(card.full_name)}`,
            `N:${escapeVCard(card.full_name)}`,
            card.company
                ? `ORG:${escapeVCard(card.company)}`
                : "",
            card.designation
                ? `TITLE:${escapeVCard(card.designation)}`
                : "",
            card.mobile_number
                ? `TEL;TYPE=CELL:${escapeVCard(card.mobile_number)}`
                : "",
            card.alternatenumber
                ? `TEL;TYPE=HOME:${escapeVCard(card.alternatenumber)}`
                : "",
            card.office_phone
                ? `TEL;TYPE=WORK:${escapeVCard(card.office_phone)}`
                : "",
            card.email
                ? `EMAIL;TYPE=WORK:${escapeVCard(card.email)}`
                : "",
            card.website
                ? `URL:${normalizeWebsite(card.website)}`
                : "",
            card.office_address
                ? `ADR;TYPE=WORK:;;${escapeVCard(card.office_address)};;;;`
                : "",
            card.linkedin
                ? `X-SOCIALPROFILE;TYPE=linkedin:${escapeVCard(card.linkedin)}`
                : "",
            "END:VCARD"
        ].filter(Boolean);
 
 
        return lines.join("\r\n") + "\r\n";
    }
 
 
    function setupSaveContact(card) {
        const button = getElement("save-contact");
 
 
        if (!button) return;
 
 
        if (vcardObjectUrl) {
            URL.revokeObjectURL(vcardObjectUrl);
        }
 
 
        const blob = new Blob(
            [createVCard(card)],
            { type: "text/vcard;charset=utf-8" }
        );
 
 
        vcardObjectUrl = URL.createObjectURL(blob);
 
 
        const filename = (
            clean(card.full_name) || "Business-Card"
        ).replace(/[^a-z0-9_-]/gi, "_");
 
 
        button.href = vcardObjectUrl;
        button.download = `${filename}.vcf`;
    }
 
 
    /* ======================================================
       SHARE BUSINESS CARD
    ====================================================== */
 
 
    function setupShareButton() {
        const button = getElement("share-button");
 
 
        if (!button) return;
 
 
        button.onclick = async () => {
            const shareData = {
                title: document.title,
                text: `Connect with ${clean(currentCard.full_name)}`,
                url: window.location.href
            };
 
 
            try {
                if (navigator.share) {
                    await navigator.share(shareData);
                } else if (navigator.clipboard) {
                    await navigator.clipboard.writeText(
                        window.location.href
                    );
 
 
                    showToast("Business card link copied!");
                } else {
                    window.prompt(
                        "Copy business card link:",
                        window.location.href
                    );
                }
            } catch (error) {
                if (error.name !== "AbortError") {
                    console.error("Share error:", error);
                    showToast("Unable to share the card.");
                }
            }
        };
    }
 
 
    /* ======================================================
       QR CODE POPUP
    ====================================================== */
 
 
    function setupQRDialog() {
        const dialog = getElement("qr-dialog");
        const button = getElement("qr-button");
        const close = getElement("close-dialog");
 
 
        if (!dialog || !button || !close) return;
 
 
        button.onclick = () => {
            if (typeof dialog.showModal === "function") {
                dialog.showModal();
            }
        };
 
 
        close.onclick = () => dialog.close();
 
 
        dialog.onclick = (event) => {
            if (event.target === dialog) {
                dialog.close();
            }
        };
    }
 
 
    /* ======================================================
       DOWNLOAD BUSINESS CARD AS IMAGE
    ====================================================== */
 
 
    function setupCardDownload() {
        const button = getElement("download-card-button");
 
 
        if (!button) return;
 
 
        button.onclick = async () => {
            if (typeof window.html2canvas !== "function") {
                showToast("Image download library is unavailable.");
                return;
            }
 
 
            const cardElement = getElement("business-card");
 
 
            try {
                const canvas = await window.html2canvas(
                    cardElement,
                    {
                        backgroundColor: null,
                        scale: 2,
                        useCORS: true
                    }
                );
 
 
                const link = document.createElement("a");
 
 
                link.download =
                    `Digital-Business-Card-${cardName}.png`;
 
 
                link.href = canvas.toDataURL("image/png");
 
 
                link.click();
 
 
            } catch (error) {
                console.error("Card download error:", error);
                showToast("Unable to download business card.");
            }
        };
    }
 
 
    /* ======================================================
       RENDER COMPLETE BUSINESS CARD
    ====================================================== */
 
 
    function populateBusinessCard(card) {
        currentCard = card;
 
 
        setEmployeeDetails(card);
        setCompanyBranding(card);
        setProfilePhoto(card);
        setContactDetails(card);
        setQRCode(card);
        setSocialLinks(card);
        setupSaveContact(card);
 
 
        const loading = getElement("card-loading");
        const error = getElement("card-error");
        const businessCard = getElement("business-card");
 
 
        if (loading) loading.hidden = true;
 
 
        if (error) error.style.display = "none";
 
 
        if (businessCard) businessCard.hidden = false;
 
 
        setText(
            "qr-description",
            `Scan to open ${clean(card.full_name)}'s digital business card.`
        );
    }
 
 
    /* ======================================================
       FETCH DATA FROM EXISTING FRAPPE API
    ====================================================== */
 
 
    async function loadBusinessCard() {
 
 
        if (!cardName) {
            showError(
                "Business card document name is missing. " +
                "Please provide ?name=DGC-DOCUMENT-NAME"
            );
            return;
        }
 
 
        try {
            const apiUrl =
                `/api/method/${API_METHOD}?name=${encodeURIComponent(cardName)}`;
 
 
            const response = await fetch(apiUrl, {
                method: "GET",
                credentials: "same-origin",
                headers: {
                    "Accept": "application/json"
                }
            });
 
 
            const result = await response.json();
 
 
            if (!response.ok || result.exc || result.exception) {
                throw new Error(
                    "Unable to retrieve business card from Frappe."
                );
            }
 
 
            // Your existing Python API returns:
            // message.success
            // message.exists
            // message.card
 
 
            const apiResult = result.message;
 
 
            if (!apiResult || !apiResult.success || !apiResult.exists) {
                throw new Error(
                    apiResult?.message || "Business card not found."
                );
            }
 
 
            const card = apiResult.card;
 
 
            if (!card) {
                throw new Error("Business card data is empty.");
            }
 
 
            populateBusinessCard(card);
 
 
        } catch (error) {
            console.error(
                "Failed to load Digital Business Card:",
                error
            );
 
 
            showError(
                error.message ||
                "Something went wrong while loading the business card."
            );
        }
    }
 
 
    /* ======================================================
       INITIALIZE PAGE
    ====================================================== */
 
 
    document.addEventListener("DOMContentLoaded", () => {
 
 
        setupShareButton();
        setupQRDialog();
        setupCardDownload();
 
 
        loadBusinessCard();
 
 
    });
 
 
 })();
 
 
 