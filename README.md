# TURKOV Modbus Library

Python-библиотека протокола Modbus RTU для приточно-вытяжных установок TURKOV.

**Статус:** репозиторий подготовлен, контракт проектируется. Рабочий код и публикация на PyPI
ещё не выполнены. До реализации изменение находится в
[OpenSpec](openspec/changes/add-turkov-modbus-protocol/proposal.md).

- Дистрибутив: `turkov-modbus-library`
- Импортируемый модуль: `turkov_modbus_library`
- Область первой версии: прошивки **2.8–2.14**, только чтение.
- Библиотека принимает `ModbusUnit` из `modbus-connection` и не зависит от Home Assistant.

Материалы производителя, карта регистров и открытые вопросы собраны в
[`docs/vent/DEVICE-FACTS.md`](docs/vent/DEVICE-FACTS.md); распознанный текст и исходные
документы лежат рядом. Порядок стендовой проверки — в
[`docs/vent/BENCH-PLAN.md`](docs/vent/BENCH-PLAN.md).

Лицензия: [MIT](LICENSE).
