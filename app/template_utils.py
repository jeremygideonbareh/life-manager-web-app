from typing import Optional
from fastapi import Request
from fastapi.templating import Jinja2Templates

_templates = Jinja2Templates(directory="app/templates")
_templates.env.cache = None


def render(request: Request, template_name: str, context: Optional[dict] = None):
    ctx = {"request": request}
    if context:
        ctx.update(context)
    return _templates.TemplateResponse(request, template_name, ctx)
