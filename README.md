# Mr Nothing OS

> **Branch scope:** On `feat/phase1-agentic-phone`, the Android engineering factory actively develops the consent-based Pixel 9 Pro launcher track described in [PROJECT-ADAPTER.md](PROJECT-ADAPTER.md). The Linux product description below remains the repository-wide direction; this branch does not change `main` or establish a flashable OS.

**Mr Nothing OS is a privacy-first, non-Android Linux operating system in development for a high-performance agentic phone.** The phone is intended to boot into the Mr Nothing interface, with a dedicated Agent Key and ordinary phone controls. This describes the product direction, not a shipped OS.

## Privacy requirements

- Run core agent tasks on-device by default, with cloud processing off unless the owner opts in.
- Encrypt local agent memory. Let the owner control which data the agent can read, review what it accessed, and delete what it retained.
- Ask before sending messages, placing calls, or sharing data off-device. Offline tasks must not silently fall back to a cloud service.

## Prototype versus product

The Android launcher, Termux modules, and Pixel 9 Pro AOSP overlay are preserved experiments. The launcher can be used to test the interface and lightweight offline workflows on the Vivo lab phone **without replacing Android**; the Vivo is not a verified target for the Linux OS. The Pixel AOSP branch is not the new OS foundation. The historical v1.0.0 release contains component archives, not a flashable phone image.

## First Linux hardware milestone

On one supported device, boot a Linux image into the Mr Nothing interface, receive a SIM call from suspend on the intended carrier, and complete an offline task (find a local note and draft a reply without sending it). Also test outgoing calls, two-way audio, and SMS. No non-Android image or physical boot has been verified, and no production handset has been selected. The prototype does not establish flagship performance.

[Historical README and prototype instructions](https://github.com/Davidcarmelalex/MrNothing-OS/blob/b537b2ef59bef466a5fc486955c645b20512ec6b/README.md) remain available for reference. They are not installation instructions for the Linux OS.
