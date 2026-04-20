import openai
import httpx
import os
import logging
from fastapi import FastAPI, Request, UploadFile, File, Form, Query, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pypdf import PdfReader
from io import BytesIO
# ------------------ Importing Custom Modules ------------------ #
from ChatHistoryManager import ChatHistoryManager
from fastapi.responses import FileResponse
from AuthManager import AuthManager

# ------------------ App Initialization ------------------ #
app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ------------------ Environment Variables ------------------ #
loglevel = os.getenv("APP_LOG_LEVEL", "INFO").upper()

# setup logging
#Look for loglevel static variable in logging module. Set it to INFO if not found.
logging.basicConfig(
    level=getattr(logging, loglevel, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logging.info(f"APP_LOG_LEVEL: {loglevel}")
logging.debug(f"OpenAI API Key: {openai.api_key}")

# ------------------ Global Variables Initialization ------------------ #
chat_manager = ChatHistoryManager()
auth_manager = AuthManager()

pdf_text = ""
pdf_filename = ""
chat_id = None

# Ensure AuthManager has an 'email' attribute
if not hasattr(auth_manager, "email"):
    auth_manager.email = ""

# ------------------ Routes ------------------ #
@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    favicon_path = os.path.join(os.path.dirname(__file__), "favicon.ico")
    if not os.path.isfile(favicon_path):
        return HTMLResponse(content="", status_code=204)
    return FileResponse(favicon_path, media_type="image/x-icon")

@app.get("/static/{file_path:path}")
async def serve_static(file_path: str):
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    full_path = os.path.join(static_dir, file_path)
    if not os.path.isfile(full_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(full_path)

@app.get("/", response_class=HTMLResponse)
async def home(request: Request, error: str = None, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    name = getattr(auth_manager, "name", "")
    email = getattr(auth_manager, "email", "")
    return templates.TemplateResponse("index.html", {"request": request, "name": name, "email": email})

@app.get("/profile", response_class=HTMLResponse)
async def profile(request: Request, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    name = getattr(auth_manager, "name", "")
    email = getattr(auth_manager, "email", "")
    return templates.TemplateResponse("profile.html", {"request": request, "name": name, "email": email})

@app.post("/profile_submit", response_class=HTMLResponse)
async def profile_submit(request: Request, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    try:
        form = await request.form()
        email = form.get("email")
        name = form.get("name")
        logging.debug(f"Profile update attempt: email={email}, name={name}")
        res = auth_manager.update_profile(email, name)
        logging.debug(f"Profile update result: {res}")
        if res.get("success"):
            return JSONResponse(
                status_code=200,
                content={"success": True, "message": "Profile updated successfully."}
            )
        else:
            logging.warning(f"Profile update failed for email: {email} - {res.get('message')}")
            return JSONResponse(
                status_code=401,
                content={"success": False, "error": res.get("message")}
            )
    except Exception as e:
        logging.error(f"Profile update failed for email: {email} - {str(e)}")
        return JSONResponse(
            status_code=401,
            content={"success": False, "error": str(e)}
        )

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/settings", response_class=HTMLResponse)
async def settings(request: Request, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    return templates.TemplateResponse("settings.html", {"request": request})

@app.get("/help", response_class=HTMLResponse)
async def help_page(request: Request, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    return templates.TemplateResponse("help.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
async def login(request: Request):
    auth_manager.clear()  # Ensure user is logged out before showing login page
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login_submit", response_class=HTMLResponse)
async def login_submit(
    request: Request
):
    try:
        form = await request.form()
        email = form.get("email")
        password = form.get("password")
        logging.debug(f"Login attempt: email={email}")
        res = auth_manager.login_user(email, password)
        logging.debug(f"Login result: {res}")
        if res.get("success"):
            return RedirectResponse(url="/", status_code=302)
        else:
            logging.warning(f"Login failed for email: {email} - {res.get('message')}")
            return JSONResponse(
                status_code=401,
                content={"success": False, "error": res.get("message")}
            )
    except Exception as e:
        logging.error(f"Login failed for email: {email} - {str(e)}")
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": f"Login failed: {str(e)}"
        })

@app.post("/signup", response_class=HTMLResponse)
async def signup(request: Request):
    try:
        name = ""
        email = ""
        # Get email, password, and name from form data
        form = await request.form()
        email_param = form.get("email")
        password_param = form.get("password")
        name_param = form.get("name")
        logging.debug(f"Signup attempt: name={name_param}, email={email_param}")
        if email_param and password_param and name_param:
            name, email = auth_manager.signup_user(name_param, email_param, password_param)
            logging.info(f"Signup successful for email: {email}")
        else:
            name = getattr(auth_manager, "name", "")
            email = getattr(auth_manager, "email", "")
            logging.warning("Signup missing required parameters.")
        return templates.TemplateResponse("login.html", {
            "request": request,
            "name": name,
            "email": email
        })
    except Exception as e:
        logging.error(f"Signup failed: {str(e)}")
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": f"Signup failed: {str(e)}"
        })

@app.get("/logout")
async def logout():
    logging.info("User logged out.")
    auth_manager.logout_user()
    return RedirectResponse(url="/login", status_code=302)

@app.get("/history", response_class=HTMLResponse)
async def history(request: Request, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    user_email = getattr(auth_manager, "email", "guest@example.com")
    history_data = chat_manager.get_user_history_grouped(user_email)
    return templates.TemplateResponse("history.html", {
        "request": request,
        "history_data": history_data,
        "user_email": user_email
    })

@app.post("/rename_title", response_class=HTMLResponse)
async def rename_title(
    request: Request,
    chat_id: str = Form(...),
    title: str = Form(...)
):

    redirect_response = auth_manager.is_authenticated()
    if redirect_response:
        return redirect_response

    user_email = getattr(auth_manager, "email", "guest@example.com")
    logging.info(f"User '{user_email}' is renaming chat '{chat_id}' to '{title}'")

    if not chat_manager.rename_title(chat_id, title):
        logging.error(f"Failed to rename chat title for chat_id '{chat_id}' by user '{user_email}'")
        raise HTTPException(status_code=400, detail="Failed to rename chat title.")
    history_data = chat_manager.get_user_history_grouped(user_email)
    logging.info(f"Returning updated history for user '{user_email}' after renaming chat.")
    return templates.TemplateResponse("history.html", {
        "request": request,
        "history_data": history_data,
        "user_email": user_email
    })
    
@app.get("/chat/{chat_id_param}", response_class=HTMLResponse)
async def resume_chat(request: Request, chat_id_param: str, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    global pdf_text, pdf_filename, chat_id
    user_email = getattr(auth_manager, "email", "guest@example.com")
    chat_data = chat_manager.get_entry(user_email, chat_id_param)
    if not chat_data:
        raise HTTPException(status_code=404, detail="Chat not found.")
    pdf_text = chat_data.get("pdf_text", "")
    pdf_filename = chat_data.get("pdf_filename", "")
    chat_id = chat_id_param
    logging.info(f"Resuming chat with ID: {chat_id}, PDF: {pdf_filename}, User: {user_email}, messages: {chat_data.get('messages', [])}")
    return templates.TemplateResponse("index.html", {
        "request": request,
        "chat_data": {"pdf_filename": pdf_filename, "messages": chat_data.get("messages", [])},
    })

@app.get("/get_chat_history", response_class=JSONResponse)
async def get_chat_history(request: Request, auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    user_email = getattr(auth_manager, "email", "guest@example.com")
    history_data = load_chat_history()
    all_chats = history_data.get("chats", [])
    grouped = {}
    for chat in all_chats:
        if chat.get("user_email") != user_email:
            continue
        folder = chat.get("folder", "Default Folder")
        grouped.setdefault(folder, []).append({
            "id": chat.get("id"),
            "title": chat.get("title")
        })
    return JSONResponse(content=grouped)

# ------------------ PDF Upload & QA ------------------ #
@app.post("/upload_pdf")
async def upload_pdf(request: Request, file: UploadFile = File(...), auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    global pdf_text, pdf_filename, chat_id
    try:
        contents = await file.read()
        reader = PdfReader(BytesIO(contents))
        text = ""
        user_email = getattr(auth_manager, "email", "guest@example.com")

        for page in reader.pages:
            text += page.extract_text() or ""

        if not text.strip():
            return JSONResponse(status_code=400, content={"success": False, "error": "PDF contains no readable text."})

        pdf_text = text
        pdf_filename = file.filename

        chat_id = chat_manager.search_chat_id(user_email, pdf_filename)
        if chat_id is None:
            chat_id = chat_manager.create_entry(user_email, pdf_text, pdf_filename)
            logging.info(f"PDF '{pdf_filename}' uploaded by user '{user_email}'. Chat ID: {chat_id}.")
        return JSONResponse(content={"success": True})

    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": f"Failed to process PDF: {str(e)}"})

@app.post("/ask", response_class=PlainTextResponse)
async def ask(request: Request, question: str = Form(...), folder: str = Form("Default Folder"), auth_check=Depends(auth_manager.is_authenticated)):
    if isinstance(auth_check, RedirectResponse):
        return auth_check
    global pdf_text, pdf_filename, chat_id
    if not pdf_text or not pdf_filename:
        return PlainTextResponse("Please upload a PDF first.", status_code=400)
    try:
        logging.info(f"Received question: '{question}' for PDF: '{pdf_filename}'")
        prompt = f"You are an assistant answering questions based on this PDF content:\n\n{pdf_text}\n\nQuestion: {question}"

        # Create HTTPX client disabling SSL verification
        client = httpx.Client(verify=False)

        # Create OpenAI client with custom HTTPX client
        openai_client = openai.OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            http_client=client
        )

        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=500,
        )
        answer = response.choices[0].message.content.strip()

        user_email = getattr(auth_manager, "email", "guest@example.com")
        if not chat_id:
            chat_id_local = chat_manager.search_chat_id(user_email, pdf_filename)
            if chat_id_local is None:
                chat_id_local = chat_manager.create_entry(user_email, pdf_text, pdf_filename)
            chat_id = chat_id_local

        chat_manager.add_entry(chat_id, [
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer}
        ])
        logging.info(f"User '{user_email}' asked: '{question}' | Assistant answered: '{answer}' | Chat ID: {chat_id} | PDF: {pdf_filename}")
        return PlainTextResponse(answer)

    except Exception as e:
        return PlainTextResponse(f"OpenAI API error: {str(e)}", status_code=500)
