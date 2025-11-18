@echo off
REM Load environment variables from .env file
for /f "delims=" %%x in (.env) do (
    set "%%x"
)

REM Start Django development server
python manage.py runserver