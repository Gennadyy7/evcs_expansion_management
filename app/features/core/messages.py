"""User-facing Russian API messages for core domain entities."""

from app.features.core.constants import CoreErrorCode

CORE_MESSAGES: dict[str, str] = {
    CoreErrorCode.ORGANIZATION_NOT_FOUND: 'Организация не найдена',
    CoreErrorCode.ORGANIZATION_REGISTRATION_CODE_ALREADY_EXISTS: (
        'Организация с указанным регистрационным кодом уже существует'
    ),
    CoreErrorCode.ORGANIZATION_IN_USE: (
        'Невозможно удалить организацию, так как она используется '
        'в площадках, подключениях к сети, договорах, этапах, '
        'разрешениях или проблемах'
    ),
    CoreErrorCode.PROGRAM_NOT_FOUND: 'Программа не найдена',
    CoreErrorCode.PROGRAM_CODE_ALREADY_EXISTS: (
        'Программа с указанным кодом уже существует'
    ),
    CoreErrorCode.PROGRAM_IN_USE: (
        'Невозможно удалить программу, так как она используется '
        'в площадках или планах развития сети'
    ),
    CoreErrorCode.PROGRAM_PERIOD_INVALID: (
        'Дата окончания программы не может быть раньше даты начала'
    ),
    CoreErrorCode.SITE_NOT_FOUND: 'Площадка не найдена',
    CoreErrorCode.SITE_CODE_ALREADY_EXISTS: (
        'Площадка с указанным кодом уже существует'
    ),
    CoreErrorCode.SITE_IN_USE: (
        'Невозможно удалить площадку, так как она используется '
        'в станциях, подключениях к сети, проектах, '
        'операционных или финансовых данных, '
        'а также во внешних идентификаторах интеграции'
    ),
    CoreErrorCode.SITE_PROGRAM_NOT_FOUND: 'Указанная программа не найдена',
    CoreErrorCode.SITE_REGION_NOT_FOUND: 'Указанный регион не найден',
    CoreErrorCode.SITE_TYPE_NOT_FOUND: 'Указанный тип площадки не найден',
    CoreErrorCode.SITE_LAND_OWNER_NOT_FOUND: (
        'Указанный правообладатель земли не найден'
    ),
}


def get_core_message(code: str) -> str:
    return CORE_MESSAGES.get(code, code)
