# Production Readiness Note - Windows EDR

## Hardhat on Windows

`@nomicfoundation/edr-win32-x64-msvc` native binding is present but may be blocked by Windows Application Control / WDAC / Smart App Control on some machines:

```
An Application Control policy has blocked this file.
...\edr.win32-x64-msvc.node
```

This is an OS security policy, not a project code defect. Hardhat compile succeeds; runtime tests require the native binding to be allowed.

### Remediation

- Run contract tests in Linux CI (provided in `.github/workflows/web3-platform-ci.yml`).
- Or run in WSL2/Linux container.
- Or have an administrator allow the specific binary per organization policy (only if trusted).
- Do not disable system security controls to work around this.

### Verification status

- `hardhat compile`: PASS
- `hardhat test`: BLOCKED by local Windows Application Control policy
