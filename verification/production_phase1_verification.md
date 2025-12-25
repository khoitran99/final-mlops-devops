# Production Verification Guide - Phase 1: Infrastructure

**Objective**: Verify that the "Single Box" server is correctly provisioned on AWS and accessible.

## 1. Prerequisites

- [ ] AWS CLI configured with `aws configure` (or environment variables).
- [ ] Terraform installed (`terraform -v`).

## 2. Deploy Infrastructure

Navigate to the infrastructure folder and apply the layout:

```bash
cd infrastructure
terraform init
terraform apply
```

- **Check**: Verify the plan shows resources to be created (EC2, EIP, SG, KeyPair).
- **Action**: Type `yes` to confirm.

## 3. Verify Connection

After Terraform completes, it will output an `ssh_command`.

1.  **Run the SSH Command**:
    ```bash
    # Example (copy exact command from terraform output)
    ssh -i generated_key.pem ubuntu@<PUBLIC_IP>
    ssh -i ./generated_key.pem ubuntu@18.138.62.41
    ```
2.  **Verify Server Specs**:
    Once inside the server, run:

    ```bash
    # Check RAM (Should be ~8GB)
    free -h

    # Check Disk (Root should be ~150GB)
    df -h /

    # Check CPU (t3.large has 2 vCPUs)
    nproc
    ```

## 4. Verify Networking

3.  **Check Internet Access**:
    ```bash
    curl -I https://google.com
    ```
    _Result_: Should return `HTTP/2 200`.

## 5. Next Steps

Once verified, proceed to **Phase 2: Software Stack**, where you will clone the repo and run `docker-compose up`.
