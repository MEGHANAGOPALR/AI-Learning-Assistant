podman stop pdf-query-app  
podman rm pdf-query-app
podman build -t pdf-query-app .
podman run -d -p 8000:8000 -v C:\podmanMount\pdf_query_app:/app/data --env-file .env --name pdf-query-app pdf-query-app
@REM timeout /t 2 >nul
podman logs --follow pdf-query-app