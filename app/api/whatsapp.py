import hmac

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.config import get_settings
from app.schemas import WhatsAppInbound
from app.worker import process_whatsapp_task


def require_hub_secret(
    x_hub_agent_secret: str | None = Header(default=None),
) -> None:
    configured = get_settings().internal_service_token
    if not configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Integração WhatsApp não configurada.",
        )
    if x_hub_agent_secret is None or not hmac.compare_digest(
        x_hub_agent_secret, configured
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Não autorizado."
        )


router = APIRouter(
    prefix="/api/v1/whatsapp",
    dependencies=[Depends(require_hub_secret)],
)


@router.post("/inbound", status_code=status.HTTP_202_ACCEPTED)
def inbound(payload: WhatsAppInbound) -> dict:
    result = process_whatsapp_task.delay(payload.model_dump(mode="json", by_alias=True))
    return {"accepted": True, "task_id": result.id}
