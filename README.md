# AWS · Docker · Kubernetes Cloud Application Deployment

Reproducible personal recreation of a postgraduate Cloud Computing deployment lab. Deploys an observable, containerized HTTP web service on a single AWS EC2-hosted K3s Kubernetes node, with two application replicas, health probes, a Kubernetes Service, versioned Docker images and rolling updates.

**Verified lab:** December 28, 2026 · AWS US East (Ohio) · Amazon Linux 2023 · K3s v1.37.4. Two application replicas deployed, release 2.0 validated, and automatic pod replacement confirmed. This is a personal recreation of the college project, not the original coursework or a managed EKS cluster.

## Architecture
```mermaid
flowchart LR
  M["Mac / Docker"] -->|"Build versioned OCI images"| T["Docker image archive"]
  T -->|"SCP + containerd import"| N
  subgraph AWS["AWS VPC · restricted security group"]
    subgraph N["EC2 Amazon Linux 2023 · K3s"]
      S["NodePort Service :30080"]
      P1["Pod 1 · HTTP :8080"]
      P2["Pod 2 · HTTP :8080"]
      S --> P1
      S --> P2
      K["Deployment controller"] -.-> P1
      K -.-> P2
    end
  end
  U["Authorized browser"] -->|"My IPv4 /32"| S
```

## Verified deployment results

| Check | Observed result |
| --- | --- |
| Docker image build | Version 1.0 and 2.0 built for Linux amd64 |
| Kubernetes deployment | Two replicas reached 1/1 Running |
| Networking | NodePort service on TCP 30080; website accessible from authorized workstation |
| Rolling release | Application upgraded to release 2.0 and showed a live serving pod |
| Pod recovery | One replica deleted intentionally; Kubernetes created a replacement and returned to two Running replicas |
| Resource troubleshooting | Observed only 41 MiB available on an approximately 1 GiB host; stopped and resized the EC2 instance to t3.small, then completed rollout without rebuilding the deployment |

### Live deployed release 2.0

![Actual release 2.0 dashboard on EC2](screenshots/release-2.png)

### Kubernetes service

![Actual Kubernetes NodePort service](screenshots/kubernetes-service.png)

### Automatic pod recovery

![Actual kubectl output showing deleted pod and new healthy replica](screenshots/pod-recovery.png)

The deleted replica ended in `2ln9m`; its replacement ended in `bsmfb`. The other replica, ending in `dh9wn`, remained Running. The webpage continued responding in the manual test. This demonstrates pod-level recovery, not zero-downtime guarantees or node-level high availability.

## Deploy

### AWS setup

Use a confirmed Free plan with credits. Launch one free-tier-eligible t3.small EC2 instance (Amazon Linux 2023 x86_64, public IPv4, 16 GB gp3 delete-on-termination). Create or reuse a private SSH key. Allow inbound TCP 22 and 30080 **from the workstation public IPv4 /32 only**. Do not expose port 6443 or any cluster-internal ports.

### Build two images on your computer

```bash
docker build --platform linux/amd64 --build-arg APP_VERSION=1.0 -t cloud-ops-web:1.0 .
docker build --platform linux/amd64 --build-arg APP_VERSION=2.0 -t cloud-ops-web:2.0 .
docker save -o cloud-ops-web.tar cloud-ops-web:1.0 cloud-ops-web:2.0
```

On macOS running Apple silicon, specifying linux/amd64 makes the image compatible with the x86 EC2 instance.

Copy the image archive and manifests to EC2 over SSH (substitute your actual key path and EC2 address):
```bash
scp -i ~/Downloads/cloud-ops-key.pem cloud-ops-web.tar ec2-user@PUBLIC_IP:~/
scp -i ~/Downloads/cloud-ops-key.pem k8s/*.yaml ec2-user@PUBLIC_IP:~/
ssh -i ~/Downloads/cloud-ops-key.pem ec2-user@PUBLIC_IP
```

### Install K3s and deploy

On your own EC2 instance, use the official K3s quick-start installer and disable bundled ingress/load-balancer plugins not needed for this NodePort lab:
```bash
curl -sfL https://get.k3s.io | sh -s - server --disable traefik --disable servicelb --prefer-bundled-bin
sudo k3s kubectl get nodes
sudo k3s ctr images import ~/cloud-ops-web.tar
sudo k3s kubectl apply -f ~/deployment.yaml -f ~/service.yaml
sudo k3s kubectl rollout status deployment/cloud-ops-web --timeout=180s
sudo k3s kubectl get pods,svc
```

Open `http://PUBLIC_IP:30080` on the authorized workstation. The page calls /api/status, showing actual pod hostname, version and uptime.

### Validate resilience and release management

* Check pods and Service: `sudo k3s kubectl get pods,svc -o wide`
* Replace one application pod (only in this personal lab): `sudo k3s kubectl delete pod POD_NAME`; use `sudo k3s kubectl get pods -w` to observe the replacement. Stop the watch with Ctrl-C.
* Roll out v2: `sudo k3s kubectl set image deployment/cloud-ops-web web=docker.io/library/cloud-ops-web:2.0`; wait for `sudo k3s kubectl rollout status deployment/cloud-ops-web`. Refresh the application until release 2.0 appears.
* Roll back: `sudo k3s kubectl rollout undo deployment/cloud-ops-web`; wait for successful rollout, then confirm 1.0 appears.
* Review application logs: `sudo k3s kubectl logs -l app=cloud-ops-web --tail=20`.

## Local tests
```bash
python3 -m unittest discover -s tests -v
```

## Cleanup
Capture actual screenshots of the deployed service, pods, and rollout/recovery results. Terminate the disposable EC2 instance and verify associated EBS storage and lab-specific resources are removed. Never share your private keys or kubeconfig.

## Limitations
Single-node Kubernetes provides pod-level resilience but not node-level availability. HTTP-only access is restricted to the operator's IP. No real customer data, external registry credentials, Kubernetes API access or production availability guarantees are included.

**Dinkar Pai** · [Portfolio](https://dinkarpai.vercel.app)
