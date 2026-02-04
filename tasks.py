from robocorp.tasks import task
from robocorp import browser
from RPA.HTTP import HTTP
from RPA.PDF import PDF
from RPA.Tables import Tables
from RPA.Archive import Archive
import os

os.makedirs("output/images", exist_ok=True)
os.makedirs("output/receipts", exist_ok=True)

@task
def order_robots_from_RobotSpareBin():
    browser.configure(slowmo=100,) 
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    open_the_intranet_website()
    accept_the_cookies()
    download_csv_file()
    inserts_order_and_collect_receipt()
    
    


def open_the_intranet_website():
    """Navigates to the given URL"""
    browser.goto("https://robotsparebinindustries.com/#/robot-order")


def accept_the_cookies():
    """Accepts the cookies on the website"""
    page = browser.page()
    page.click("text=OK")


def download_csv_file():
    """Downloads excel file from the given URL"""
    http = HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", overwrite=True)
    


def get_order():
   """
   Reads the orders CSV file and returns it as a table (list of dicts)
   """
   tables = Tables()
   orders = tables.read_table_from_csv("orders.csv", header=True)
   return orders



def fill_and_submit_order_form(order):
    """Fills in the order form and submits it"""
    page = browser.page()
    
    page.select_option("#head", str(order["Head"]))
    page.click(f"#id-body-{order['Body']}")
    page.fill("input[placeholder='Enter the part number for the legs']", order["Legs"])
    page.fill("#address", str(order["Address"]))
    
    
def export_as_pdf(order_number):
    page = browser.page()
    receipt_html = page.locator("#receipt").inner_html()

    pdf_path = f"output/receipts/receipt_{order_number}.pdf"

    pdf = PDF()
    pdf.html_to_pdf(f"<html><body>{receipt_html}</body></html>", pdf_path)



def take_robot_screenshot(order_number):
    page = browser.page()

    robot_image = page.locator("#robot-preview-image")

    robot_image.screenshot(
        path=f"output/images/robot_{order_number}.png"
    )


def inserts_order_and_collect_receipt():
    """Inserts the order and collects the receipt as PDF and screenshot"""
    page = browser.page()
    orders= get_order()

    for order in orders:
        fill_and_submit_order_form(order)
        submit_order_with_retry()
        
        take_robot_screenshot(order["Order number"])
        export_as_pdf(order["Order number"])

        embed_screenshot_to_receipt(
            screenshot=f"output/images/robot_{order['Order number']}.png",
            pdf_file=f"output/receipts/receipt_{order['Order number']}.pdf"
        )
        
        page.click("text=ORDER ANOTHER ROBOT")
        accept_the_cookies()
        """provv"""


def submit_order_with_retry(max_retries=5):
    page = browser.page()

    for attempt in range(max_retries):
        page.click("id=order")

        try:
            page.wait_for_selector("#receipt", timeout=4000)
            return  # successo
        except:
            if page.locator(".alert-danger").is_visible():
                print(f"Retry {attempt + 1}/{max_retries}") 
            else:
                raise  # errore sconosciuto

    raise RuntimeError("Order failed after maximum retries")

def embed_screenshot_to_receipt(screenshot, pdf_file):
    pdf = PDF()
    pdf.add_files_to_pdf(
        files=[screenshot],
        target_document=pdf_file,
        append=True
    )


def archive_receipts():
    """Creates a ZIP archive of the receipts and images"""

    library = Archive() 
    library.archive_folders_with_zip("output/receipts", "output/receipts.zip")


