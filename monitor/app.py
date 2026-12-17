import subprocess
import streamlit as st


APP_TITLE="Incident Command Center Log Monitor"
APP_ICON="🖥️"


st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON, layout="wide")

CONTAINERS = [
    {
        "name": "FastAPI Backend",
        "container": "incident-backend",
        "description": "API requests and application errors",
    },
    {
        "name": "Celery Worker",
        "container": "incident-worker",
        "description": "Background investigation tasks",
    },
    {
        "name": "Celery Beat",
        "container": "incident-celery-beat",
        "description": "Scheduled simulator polling",
    },
    {
        "name": "RabbitMQ",
        "container": "incident-rabbitmq",
        "description": "Message broker",
    },
    {
        "name": "Redis",
        "container": "incident-redis",
        "description": "Cache and Celery result backend",
    },
    {
        "name": "PostgreSQL",
        "container": "incident-postgres",
        "description": "Application database",
    },
    {
        "name": "MCP Server",
        "container": "incident-mcp-server",
        "description": "AI operational tools",
    },
]


def docker_command(args):
    try:
        return subprocess.run(
            ["docker", *args],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except FileNotFoundError:
        return None
    except subprocess.TimeoutExpired:
        return None


def get_container_status(container):
    result = docker_command([
        "inspect",
        "--format",
        "{{.State.Status}}{{if .State.Health}} / {{.State.Health.Status}}{{end}}",
        container,
    ])

    if result is None:
        return "Docker unavailable"

    if result.returncode != 0:
        return "Container not found"

    return result.stdout.strip()


def get_container_logs(container):
    result = docker_command([
        "logs",
        "--tail",
        "100",
        "--timestamps",
        container,
    ])

    if result is None:
        return "Unable to connect to Docker."

    if result.returncode != 0:
        return result.stderr.strip() or "Unable to retrieve logs."

    # Docker may write application logs to either stdout or stderr.
    logs = result.stdout + result.stderr

    return logs[-18000:] if logs else "Waiting for logs..."


def render_container(item):
    name: str = item["name"]
    container: str = item["container"]

    status = get_container_status(container)
    logs = get_container_logs(container)

    running = status.startswith("running")
    color = "🟢" if running else "🔴"

    with st.container(border=True):
        st.subheader(name)
        st.caption(item["description"])

        st.markdown(f"**{color} {status}**")

        with st.container(height=320, border=True):
            st.text(logs)


st.title(f"{APP_ICON} {APP_TITLE}")
st.caption("Infrastructure and application monitoring dashboard")
st.markdown("---")


@st.fragment(run_every="3s")
def live_monitor():
    st.caption("Logs refresh automatically every 3 seconds.")

    for start in range(0, len(CONTAINERS), 2):
        columns = st.columns(2)

        for column, item in zip(
            columns,
            CONTAINERS[start:start + 2],
        ):
            with column:
                render_container(item)


live_monitor()

st.markdown("---")
st.caption("Prototype monitor | Docker-based log monitoring")
