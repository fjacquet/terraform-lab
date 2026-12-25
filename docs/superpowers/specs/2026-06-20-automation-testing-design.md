# Terraform-Lab Automation & Testing Design

## Purpose
This document outlines the design for the unified automation and testing pipeline for the `terraform-lab` project. The goal is to dramatically improve the local developer experience (DX) and reliability by automating Python environment management, streamlining the Terraform-to-Ansible handoff, and introducing multi-layered verification tests.

## Architecture

The automation relies on a **"Makefile as a Frontend"** approach. The `Makefile` serves as the declarative entrypoint for all operations, masking the complexity of python virtual environments and retry loops. Procedural logic is delegated to robust Python and Bash scripts.

### Key Components

1.  **Virtual Environment Manager (`uv`)**: The Makefile automatically creates and utilizes a `.venv` managed by `uv`. This ensures high-speed, isolated installations of Ansible, Pytest, and AWS utilities (Boto3).
2.  **Smart Connectivity Checker**: A Python script (`bin/wait_ready.py`) utilizing Python's `concurrent.futures` and Ansible's dynamic inventory to poll SSH/WinRM ports concurrently, enabling a smooth handoff between Terraform provisioning and Ansible configuration.
3.  **Pre-Deployment Linting**: An integrated `lint` target grouping Terraform formatting/validation with `tflint`, `yamllint`, and `ansible-lint`.
4.  **Post-Deployment Verification**: A dual-layered approach comprising:
    *   **In-VM Verification**: An Ansible playbook (`playbooks/verify.yml`) that validates running services (AD, Guacamole).
    *   **Infrastructure Verification**: A Pytest suite (`tests/test_infra.py`) utilizing Boto3 to assert correct AWS resource creation (VPCs, Subnets, Route53, Security Groups).

## Component Designs

### Directory Layout
```text
terraform-lab/
├── Makefile                     # Declarative frontend command runner
├── bin/
│   └── wait_ready.py            # Smart SSH/WinRM ping check tool (Python)
├── tests/
│   ├── conftest.py              # Pytest configuration & fixtures
│   └── test_infra.py            # Boto3 AWS infrastructure assertions
└── playbooks/
    └── verify.yml               # Ansible playbook for in-VM functional tests
```

### The Makefile
- Utilizes variables to map binaries securely to the local `.venv`.
- Exports key optimizations suggested in the README (`TF_CLI_ARGS=-parallelism=50`, `TF_REGISTRY_CLIENT_TIMEOUT=15`).
- Enforces the `CLAUDE.md` standard by prefixing all Terraform commands with `rtk`.
- Targets include: `help`, `setup`, `lint`, `plan`, `deploy`, `wait-ready`, `bastion`, `sys-config`, `app-config`, `verify`, `deploy-all`, and `destroy`.

### Smart Connectivity Check (`bin/wait_ready.py`)
- Executes `.venv/bin/ansible-inventory -i inventory/aws_ec2.yaml --list`.
- Parses the JSON output to determine target IPs and OS groupings.
- Uses `tag_system_windows` and `tag_system_management` variables to distinguish Windows machines (port `5985` HTTP WinRM) from Linux (port `22` SSH).
- Polls sockets using a `ThreadPoolExecutor` up to a defined timeout (e.g., 5 minutes) with visual, colored console feedback.

### Dual-Layered Verification
1.  **playbooks/verify.yml**: 
    - Windows AD check: Connects via WinRM and runs a PowerShell script to test Active Directory Domain connectivity (`[System.DirectoryServices.ActiveDirectory.Domain]::GetCurrentDomain()`).
    - Linux Bastion check: Validates `tomcat9` `systemd` state and uses the `uri` module to check HTTP `200/302` on `http://localhost:8080/guacamole`.
2.  **tests/test_infra.py**:
    - Pytest framework utilizing a `boto3` client initialized in `conftest.py`.
    - `test_vpc_exists`: Asserts the lab VPC exists and is 'available'.
    - `test_subnets_partitioned`: Asserts the existence of at least 4 partitioned subnets.
    - `test_security_groups_rules`: Asserts critical SGs like `ssh` and `rdp` exist.
    - `test_route53_zones`: Asserts the `ez-lab.xyz` hosted zone is registered.

## Self-Review Checks
- [x] Placeholder scan: No unresolved TBDs or TODOs.
- [x] Internal consistency: The tools proposed align with the Makefile approach.
- [x] Scope check: Cleanly scoped strictly to the DX & Reliability tracks requested.
- [x] Ambiguity check: Clarified the exact ports and mechanisms used for the wait-ready script.
