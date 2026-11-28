# Руководство пользователя AELEV Deep Screening Provider

## Что умеет сервис

Сервис ищет в собранных материалах сайта источники регулярно обновляемых сведений и способы выполнить конкретное действие. Например, он может найти страницу ежедневных наблюдений или документацию формы отправки показаний. Результат содержит найденные точки, подтверждающие материалы и то, что осталось неизвестным.

Приложение собирает материалы сайта и передаёт их провайдеру. Провайдер запрашивает оценку у модели, проверяет ответ и возвращает структурированный результат. Приложение решает, как его использовать.

## Что потребуется

Для локальной проверки нужны Docker Engine на Linux или Docker Desktop на macOS, ключ с доступом к модели выбранного выпуска и исходящее HTTPS-подключение к адресу `api.endpoint` из профиля этого выпуска. Для примеров запросов нужны `curl` и Python 3. Команды выполняются на машине с Docker, из корня клонированного репозитория `AELEVDeepScreeningProvider`. [Профиль исполнения](provider.lock.json)

Создайте файл `.env.local` из [шаблона](.env.local.example). Повторное выполнение сохраняет его содержимое.

```sh
if [ ! -e .env.local ] && [ ! -L .env.local ]; then
    (umask 077; set -C; cat .env.local.example > .env.local)
fi
chmod 600 .env.local
```

Откройте `.env.local` в редакторе и замените значение-заполнитель после `=` ключом доступа к модели выбранного выпуска. Имя переменной возьмите из шаблона. Файл исключён из Git.

## Первый запуск

Соберите и запустите один контейнер. В примере HTTP доступен на `127.0.0.1:18486` для проверки с этой машины. Для подключения с других машин используется [сетевое размещение](#сетевое-размещение).

```sh
docker build --target runtime -t aelev-deep-screening-provider:local . &&
    credential_dir="$HOME/.config/aelev/deep-screening-provider-local" &&
    install -d -m 700 "$credential_dir" &&
    install -m 640 -g "$(id -g)" .env.local "$credential_dir/credential.env" &&
    docker run --detach --rm --name aelev-deep-screening-provider-local \
        --publish 127.0.0.1:18486:18486 \
        --env AELEV_PROVIDER_INSECURE_HTTP=1 \
        --read-only --tmpfs /tmp:rw,size=16m,mode=1777 \
        --cap-drop ALL --security-opt no-new-privileges \
        --group-add "$(id -g)" \
        --mount "type=bind,source=$credential_dir/credential.env,target=/run/secrets/provider/credential.env,readonly" \
        aelev-deep-screening-provider:local
```

`/healthz` проверяет, что процесс отвечает. `/readyz` даёт HTTP 200 и `{"status":"ready"}`, когда провайдер готов принимать запросы на анализ. При HTTP 503 причину ищите в поле `detail`. Обе проверки выполняются без вызова модели.

```sh
curl --include http://127.0.0.1:18486/healthz
curl --include http://127.0.0.1:18486/readyz
```

## Первый запрос

Выполните из того же каталога. Пример вычисляет `release_digest` из файла `release.json` выбранного выпуска и отправляет синтетические материалы. Запрос вызывает вычислительный API и может расходовать квоту.

```sh
python3 - <<'PY'
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

base_url = "http://127.0.0.1:18486"
subject = {
    "policy_ref": "sha256:" + "1" * 64,
    "publication_id": "demo-publication",
    "title": "Открытые данные об уровне воды в реках",
    "description": "Найти открытый источник обновляемых данных об уровне воды.",
    "source_language": "ru",
    "positive_terms": ["уровень воды"],
    "negative_terms": [],
}
canonical = json.dumps(subject, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
subject["snapshot_digest"] = "sha256:" + hashlib.sha256(canonical.encode()).hexdigest()
text = "Уровни воды публикуются каждое утро. В таблице указаны даты и уровни."
url = "https://example.test/measurements"
model_input = {
    "schema_version": 1,
    "semantic_profile": "sensor-surface-evidence-v2",
    "target_url": url,
    "subject_snapshot": subject,
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "documents": [{
        "url": url,
        "text": text,
        "content_digest": "sha256:" + hashlib.sha256(text.encode()).hexdigest(),
    }],
}

with urlopen(base_url + "/readyz", timeout=10) as response:
    if json.load(response) != {"status": "ready"}:
        raise SystemExit("Провайдер не готов")

release_digest = "sha256:" + hashlib.sha256(Path("release.json").read_bytes()).hexdigest()

request = Request(
    base_url + "/v1/analyze",
    data=json.dumps({
        "schema_version": 1,
        "owner": "deep-screening",
        "task": "SENSOR_SURFACE",
        "request_id": "local-example-1",
        "release_digest": release_digest,
        "input": model_input,
    }).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=250) as response:
    print(response.status, response.read().decode())

PY
```

При HTTP `200` результат находится в `output`. Поле `decision` содержит `SUITABLE` (подходит), `UNSUITABLE` (не подходит) или `REVIEW` (нужна проверка). В `candidates` находятся найденные точки, а в `unknown_scope` — ограничения оценки.

Для остановки выполните `docker stop aelev-deep-screening-provider-local`. Если нужно заменить ключ, остановите этот контейнер, измените `.env.local` и повторите блок запуска.

## Как подключить своё приложение

Отправляйте `POST /v1/analyze` с JSON из шести полей `schema_version`, `owner`, `task`, `request_id`, `release_digest` и `input`. Используйте `schema_version: 1`, `owner: "deep-screening"` и `task: "SENSOR_SURFACE"`. Приложение задаёт идентификатор запроса. `release_digest` — хеш выбранного файла `release.json`, который можно сверить с `release_digest` в заголовке `X-AELEV-Compute-Readiness` ответа `GET /readyz`. Хеш образа Docker задаётся отдельно при установке. [Формат запроса и ответа](contracts/opaque-compute-v1.json)

В рабочем запросе передайте в `input` профиль `sensor-surface-evidence-v2`, адрес цели `target_url`, время начала сбора `observed_at`, опубликованный снимок темы `subject_snapshot` и до восьми документов. У каждого документа укажите URL и `content_digest` собранного материала. Если передаёте изображения или PDF, предел вложений составляет 512 КиБ суммарно. Подтверждения в ответе относятся к переданным материалам. [Схема входных данных и результата](contracts/sensor-surface-evidence-v2.json)

Сохраняйте `request_id` у себя, чтобы связать ответ с заданием. Для проверки готовности используйте `GET /readyz`. Живость процесса проверяйте через `GET /healthz`. Доступ к модели и квота проверяются при первом запросе.

### Сетевое размещение

Для установки в AELEV используйте вычислительную станцию Deep Screening из AELEVDiscoveryResearchPlatform. На хосте провайдера укажите образ, адрес, порт и путь к файлу ключа в настройках станции. Из каталога соответствующего сервиса выполните `doctor`, `prepare`, `start` и `status` по инструкции. [Команды и настройки станции](https://github.com/sapogov1978/AELEV-discovery-research-platform/blob/main/services/discovery-engine/deep-screening/USER_MANUAL.md#вычислительный-модуль)

Для своего сетевого клиента настройте HTTPS-адрес провайдера, доверенный центр выдачи и клиентский сертификат с ключом. Используйте те же пути и JSON. Взаимная проверка сертификатов разрешает запросы настроенному клиенту и защищает передаваемые материалы. [Настройка сертификатов для сетевого размещения](docs/adr/0003-owner-managed-mtls-lifecycle.md)

## Ошибки и что делать

Для локального примера посмотреть сообщения можно командой `docker logs --tail 50 aelev-deep-screening-provider-local`.

| Что видно | Что это значит и что проверить |
|---|---|
| Клиент не может подключиться | Проверьте, запущен ли контейнер, и сверьте адрес и порт. |
| `BLOCKED` / `PROVIDER_CREDENTIAL_UNREADABLE` | Провайдер не прочитал ключ. Сверьте имя переменной с шаблоном, проверьте значение ключа, путь к файлу и права на него. |
| `404` или `405` | Проверьте путь, метод и версию образа. Для анализа используется `POST /v1/analyze`. |
| `422 DSS_PROVIDER_REQUEST_INVALID` | Проверьте поля запроса, `release_digest` и версию входных данных. |
| `503 PROVIDER_BUSY` | Провайдер уже выполняет запрос. Повторите с паузой. |
| `503 PROVIDER_DEADLINE_EXCEEDED` | Время обработки истекло. Проверьте соединение с вычислительным API и объём материалов. |
| `503 PROVIDER_RUNTIME_UNAVAILABLE` | Проверьте исходящий HTTPS, действительность ключа, доступ к модели и квоту проекта. |
| `503 PROVIDER_OUTPUT_LIMIT_EXCEEDED` | Модель не завершила ответ. Уменьшите объём передаваемых материалов. |
| `503 PROVIDER_RUNTIME_RESPONSE_INVALID` или `PROVIDER_RUNTIME_EVIDENCE_INVALID` | Ответ модели не прошёл проверку. Если ошибка повторяется, передайте сопровождающему код, время и `request_id`. |
| Ошибка при установлении HTTPS-соединения или `503 PROVIDER_TLS_IDENTITY_UNAVAILABLE` | Для сетевой установки проверьте адрес и данные подключения у администратора станции. |
