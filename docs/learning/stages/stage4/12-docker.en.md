# Docker Basics (Checklist: Companion Knowledge 12-docker)

> Note: the current VM has no Docker (container execution is blocked by kernel restrictions); this lesson's commands are a study checklist and the examples only simulate generating config — do the hands-on work on your local computer. Deployment 08-docker covers FastAPI deployment; this lesson fills in the general basics.

## 1. What problem containers solve

"It runs on my machine" is the classic software-collaboration accident: different Python versions, missing system libraries, drifting dependency versions. Docker packages the application together with its runtime environment into an image, and any machine with Docker can pull it and run it consistently. It solves **environment consistency and isolation**, not performance.

## 2. Core concepts

| Concept | Analogy | Explanation |
|---|---|---|
| Dockerfile | Recipe | The instruction list for building an image |
| Image | Frozen semi-finished dish | Read-only template, stored in layers |
| Container | The finished dish | A running instance of an image, with its own filesystem and network |
| Volume | External hard drive | Persistent data, independent of the container life cycle |
| Registry | Image warehouse | Docker Hub and the like, distributing images |

Images are layered: each Dockerfile instruction produces a layer, and layers can be cached and reused. That is why "install dependencies first, copy code after" builds fast (covered in Deployment 08).

## 3. Containers vs. virtual machines

A virtual machine virtualizes a whole set of hardware and runs an independent operating system: strong isolation but heavy (GB scale, minutes to start). A container shares the host kernel and isolates only process, filesystem, and network namespaces: light (MB scale, seconds to start). The cost: container escape risk is higher than with VMs, so running untrusted code needs extra hardening; and Linux containers depend on the Linux kernel, so on Windows/macOS Docker actually runs inside a lightweight VM.

## 4. Common commands checklist

```bash
# Images
docker build -t myapp:0.1.0 .        # build from the Dockerfile
docker images                        # list local images
docker pull python:3.12-slim         # pull an image
docker rmi myapp:0.1.0               # delete an image

# Containers
docker run -d --name myapp -p 8000:8000 myapp:0.1.0
docker ps                            # running containers
docker logs -f myapp                 # follow logs
docker exec -it myapp bash           # enter the container to troubleshoot
docker stop myapp && docker rm myapp # stop and delete

# Cleanup
docker system df                     # see disk usage
docker image prune                   # clean up unused images
```

Common `run` flags: `-d` background, `-p` port mapping, `-e` environment variables, `-v` mount a volume, `--restart unless-stopped` auto-restart, `--rm` delete on exit (one-off tasks).

## 5. Networking and ports

Each container has its own network namespace. `-p 8000:8000` forwards host port 8000 to container port 8000; the service inside the container must bind `0.0.0.0` — bound to `127.0.0.1`, forwarded traffic cannot get in. In compose, services on the same network can reach each other by service name (e.g. `db:5432`) without writing IPs.

## 6. Data persistence

A container's writable layer disappears when the container is deleted. Data that must be kept:

```bash
docker run -v mydata:/app/data myapp:0.1.0      # named volume, managed by Docker
docker run -v /host/path:/app/data myapp:0.1.0  # bind-mount a host directory
```

Databases, uploaded files, and SQLite database files must all land on a volume. In development, bind-mounting the source directory makes code changes take effect immediately (with hot reload); in production, bake the code into the image.

## 7. docker compose: multi-service orchestration

```yaml
services:
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      - LLM_API_KEY=<your key>
    depends_on: [db]
  db:
    image: postgres:16
    volumes: ["pgdata:/var/lib/postgresql/data"]
volumes:
  pgdata:
```

`docker compose up -d` starts all services in one go; `docker compose down` stops them (adding `-v` deletes volumes too — use with care). Local integration dependencies (databases, Redis, MQTT brokers) are compose's home turf: clean start/stop without polluting the host environment.

## 8. Relation to this project

The starter: use compose locally for dependencies and deploy the application containerized (Deployment 08). The vehicle-telematics project: run the MQTT broker (EMQX/Mosquitto) in a container for local integration, with the T-Box simulator and FastAPI as separate services, the whole set brought up by one compose file. Once Docker basics are mastered, cloud container platforms (Deployment 06) are just moving the compose idea to the cloud.

## Common pitfalls

- **Data not on a volume**: deleting the container loses all data; fatal for databases especially.
- **Binding 127.0.0.1 inside the container**: port mapping does not connect, and troubleshooting takes forever.
- **Using the latest image tag**: not reproducible, cannot roll back.
- **Secrets baked into the image**: distributing the image leaks them; inject at runtime.
- **Disk filled by images/logs**: prune regularly and configure log rotation.
- **compose down -v deleting data volumes by mistake**: `-v` deletes data; use with care in production.
- **Editing code inside the container as a fix**: it vanishes on rebuild; changes must go back into the Dockerfile/source.

## Chapter self-check

- [ ] Can explain the five concepts: Dockerfile, image, container, volume, registry;
- [ ] Can explain the difference between containers and virtual machines;
- [ ] Is familiar with the build/run/ps/logs/exec/stop/rm commands;
- [ ] Knows the relationship between port mapping and 0.0.0.0;
- [ ] Can write a multi-service compose file and explain what volumes are for.
