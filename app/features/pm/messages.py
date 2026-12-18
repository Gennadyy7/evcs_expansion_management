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
    PmErrorCode.STAGE_EXECUTION_NOT_FOUND: 'Этап проекта не найден',
    PmErrorCode.STAGE_EXECUTION_PROJECT_STAGE_ALREADY_EXISTS: (
        'Этап с указанной комбинацией проекта и номера этапа уже существует'
    ),
    PmErrorCode.STAGE_EXECUTION_IN_USE: (
        'Невозможно удалить этап, так как к нему привязаны зависимости этапов, '
        'документы или проблемы'
    ),
    PmErrorCode.STAGE_EXECUTION_PROJECT_NOT_FOUND: 'Указанный проект не найден',
    PmErrorCode.STAGE_EXECUTION_STAGE_NOT_FOUND: (
        'Указанный номер этапа не найден в справочнике этапов'
    ),
    PmErrorCode.STAGE_EXECUTION_ORGANIZATION_NOT_FOUND: (
        'Указанная ответственная организация не найдена'
    ),
    PmErrorCode.STAGE_EXECUTION_DATES_INVALID: (
        'Дата окончания этапа не может быть раньше даты начала '
        '(для базового плана и фактических дат)'
    ),
    PmErrorCode.PROJECT_DOCUMENT_NOT_FOUND: 'Документ проекта не найден',
    PmErrorCode.PROJECT_DOCUMENT_IN_USE: (
        'Невозможно удалить документ, так как он используется в разрешениях, '
        'приёмочных документах поставок или отчётах пусконаладочных испытаний'
    ),
    PmErrorCode.PROJECT_DOCUMENT_PROJECT_NOT_FOUND: 'Указанный проект не найден',
    PmErrorCode.PROJECT_DOCUMENT_STAGE_NOT_FOUND: 'Указанный этап проекта не найден',
    PmErrorCode.PERMIT_NOT_FOUND: 'Разрешение не найдено',
    PmErrorCode.PERMIT_PROJECT_NOT_FOUND: 'Указанный проект не найден',
    PmErrorCode.PERMIT_DOCUMENT_NOT_FOUND: 'Указанный документ не найден',
    PmErrorCode.PERMIT_ORGANIZATION_NOT_FOUND: (
        'Указанная ответственная организация не найдена'
    ),
}


def get_pm_message(code: str) -> str:
    return PM_MESSAGES.get(code, code)
