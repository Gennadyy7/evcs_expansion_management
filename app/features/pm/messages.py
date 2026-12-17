"""User-facing Russian API messages for project management entities."""

from app.features.pm.constants import PmErrorCode

PM_MESSAGES: dict[str, str] = {
    PmErrorCode.PROJECT_NOT_FOUND: 'Проект не найден',
    PmErrorCode.PROJECT_CODE_ALREADY_EXISTS: (
        'Проект с указанным кодом уже существует'
    ),
    PmErrorCode.PROJECT_IN_USE: (
        'Невозможно удалить проект, так как к нему привязаны этапы, объём работ, '
        'документы, разрешения, договоры, заказы, строительно-монтажные работы, '
        'испытания, проблемы или финансовые данные'
    ),
    PmErrorCode.PROJECT_SITE_NOT_FOUND: 'Указанная площадка не найдена',
    PmErrorCode.PROJECT_DATES_INVALID: (
        'Дата окончания базового плана не может быть раньше даты начала'
    ),
}


def get_pm_message(code: str) -> str:
    return PM_MESSAGES.get(code, code)
