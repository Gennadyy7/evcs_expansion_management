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
    CoreErrorCode.STATION_NOT_FOUND: 'Зарядная станция не найдена',
    CoreErrorCode.STATION_CODE_ALREADY_EXISTS: (
        'Зарядная станция с указанным кодом уже существует'
    ),
    CoreErrorCode.STATION_MANUFACTURER_SERIAL_ALREADY_EXISTS: (
        'Зарядная станция с указанной комбинацией производителя '
        'и серийного номера уже существует'
    ),
    CoreErrorCode.STATION_IN_USE: (
        'Невозможно удалить зарядную станцию, так как к ней привязаны '
        'зарядные устройства (EVSE), поставки, финансовые данные, аварии, '
        'сеансы зарядки или внешние идентификаторы интеграции'
    ),
    CoreErrorCode.STATION_SITE_NOT_FOUND: 'Указанная площадка не найдена',
    CoreErrorCode.STATION_CHARGER_TYPE_NOT_FOUND: (
        'Указанный тип зарядного оборудования не найден'
    ),
    CoreErrorCode.STATION_POWER_INVALID: (
        'Ограничение одновременной мощности должно быть больше нуля '
        'и не превышать паспортную мощность станции'
    ),
    CoreErrorCode.STATION_DATES_INVALID: (
        'Дата вывода из эксплуатации не может быть раньше даты ввода в эксплуатацию'
    ),
    CoreErrorCode.EVSE_NOT_FOUND: 'Зарядное устройство (EVSE) не найдено',
    CoreErrorCode.EVSE_CODE_ALREADY_EXISTS: (
        'Зарядное устройство с указанным кодом уже существует'
    ),
    CoreErrorCode.EVSE_STATION_POSITION_ALREADY_EXISTS: (
        'Зарядное устройство с указанной комбинацией станции и позиции уже существует'
    ),
    CoreErrorCode.EVSE_IN_USE: (
        'Невозможно удалить зарядное устройство (EVSE), так как к нему привязаны '
        'коннекторы, испытания, зарядные сессии, простои, аварии, суточные данные '
        'или внешние идентификаторы интеграции'
    ),
    CoreErrorCode.EVSE_STATION_NOT_FOUND: ('Указанная зарядная станция не найдена'),
    CoreErrorCode.EVSE_DATES_INVALID: (
        'Дата вывода из эксплуатации не может быть раньше даты ввода в эксплуатацию'
    ),
    CoreErrorCode.GRID_CONNECTION_NOT_FOUND: ('Подключение к электросети не найдено'),
    CoreErrorCode.GRID_CONNECTION_SITE_NOT_FOUND: ('Указанная площадка не найдена'),
    CoreErrorCode.GRID_CONNECTION_UTILITY_NOT_FOUND: (
        'Указанная сетевая организация не найдена'
    ),
    CoreErrorCode.CONNECTOR_NOT_FOUND: ('Разъём зарядного оборудования не найден'),
    CoreErrorCode.CONNECTOR_EVSE_NO_ALREADY_EXISTS: (
        'Разъём с указанной комбинацией устройства (EVSE) и номера уже существует'
    ),
    CoreErrorCode.CONNECTOR_IN_USE: (
        'Невозможно удалить разъём, так как он используется '
        'в зарядных сессиях или внешних идентификаторах интеграции'
    ),
    CoreErrorCode.CONNECTOR_EVSE_NOT_FOUND: (
        'Указанное зарядное устройство (EVSE) не найдено'
    ),
    CoreErrorCode.CONNECTOR_TYPE_NOT_FOUND: ('Указанный тип разъёма не найден'),
    CoreErrorCode.SITE_CAPACITY_NOT_FOUND: (
        'Запись истории мощности площадки не найдена'
    ),
    CoreErrorCode.SITE_CAPACITY_SITE_NOT_FOUND: ('Указанная площадка не найдена'),
    CoreErrorCode.SITE_CAPACITY_PERIOD_INVALID: (
        'Дата окончания периода действия должна быть позже даты начала'
    ),
    CoreErrorCode.SITE_CAPACITY_PERIOD_OVERLAP: (
        'Период действия пересекается с существующей записью '
        'истории мощности этой площадки'
    ),
}


def get_core_message(code: str) -> str:
    return CORE_MESSAGES.get(code, code)
