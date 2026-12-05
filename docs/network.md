# Network setup: two and three laptops (M2)

How to run Look & Ask across laptops, check the connections, and measure the timings for the report.
The core demo is single-device; the multi-laptop layouts are the stretch goal (see the README).

## Who runs what

| Laptop (`this_device`) | Owner and hardware | `three-laptops` | `two-laptops` |
|---|---|---|---|
| `apu` | Abdelmounaim: Ryzen AI APU, Windows | orchestrator 8010, OCR 8003, web UI 7860 | same |
| `rtx3060` | Arshdeep: Legion 5, RTX 3060, Arch Linux | LLM and vision 8001 (with Ollama) | LLM and vision 8001, speech-to-text 8002 |
| `rtx5070` | Yasar: RTX 5070, Windows 11 | speech-to-text 8002 | not used |

Only two kinds of connection cross the network:

| From | To | Port | What for |
|---|---|---|---|
| `apu`: orchestrator | `rtx3060` | 8001 | describe the photo, then answer the question |
| `apu`: orchestrator, and the web UI's **Transcribe** button | `rtx5070` (`rtx3060` in two-laptops) | 8002 | speech-to-text |

Everything else stays on one laptop: the orchestrator calls OCR on `127.0.0.1`, and LLM and vision
calls Ollama on `127.0.0.1:11434`. So the only ports to open are **8001 on the RTX 3060 laptop** and
**8002 on the speech-to-text laptop**. The APU laptop needs no open port, unless people open the web
UI from other devices (7860) or run the timing script from another laptop (8010). Ollama's 11434
does not need to be reachable: LLM and vision runs on the same laptop, and Ollama only listens on
`127.0.0.1` unless told otherwise.

## 1. Before the day, at home

The downloads are large; do not do them over a phone hotspot.

1. `git pull` on `main`, so every laptop runs the same code.
2. Install. **Windows:** `installer\install.bat`. Pick the layout, which laptop this is, the tools,
   and tick the firewall box. **Arch:** copy `config/config.example.yaml` to `config/config.yaml`,
   set the layout and `this_device`, then `./run.sh --install`.
3. Download the models:
   - **RTX 3060 (Arch):** install Ollama, then `ollama pull gemma3:4b`. On Windows the installer
     does this itself.
   - **RTX 5070:** set `cuda: true`, then start the services once (`.\run.ps1`). This downloads
     the Whisper `small` model (about 480 MB).
   - **APU:** make sure Tesseract is installed (the installer offers it).
4. Run each laptop's part once on its own to catch install problems early.

## 2. Put the laptops on one network

| Option | Good | Watch out for |
|---|---|---|
| **Phone hotspot** | Quick, works in any room | Data use (do downloads at home). A few phones keep their clients apart; `check_network` shows it. |
| **Router or switch, Ethernet** | Fastest and steadiest timings | A router hands out addresses. With a plain switch, set fixed addresses: `192.168.50.10` (rtx3060), `.11` (apu), `.12` (rtx5070), mask `255.255.255.0`. These match the placeholders in the layout files. |
| **Tailscale** (offered by the installer) | Works on any network, including campus Wi-Fi; names instead of numbers | Everyone signs in to the same tailnet. When a direct path is blocked, traffic is relayed through Tailscale's servers, which is slower. Note it next to the timings. |

**Campus Wi-Fi** often blocks laptops from reaching each other ("client isolation"). If
`check_network` gets no reply from every other laptop, switch to a hotspot or Tailscale.

**`ping` is not a good test.** Windows blocks ping by default, so a failed ping does not mean the
services are unreachable. Use `check_network` (step 6) instead.

## 3. Find each laptop's address

- **Windows:** `ipconfig`, then the "IPv4 Address" under the Wi-Fi or Ethernet adapter.
- **Arch:** `ip -4 addr`, then the `inet` line of the Wi-Fi or Ethernet interface.
- **Tailscale:** `tailscale ip -4`, or just the machine name shown by `tailscale status`.
- `python -m scripts.check_network` also prints the address this laptop uses toward each other
  laptop.

Addresses from a hotspot or router can change when a laptop reconnects. If a connection that worked
stops, check the addresses again.

## 4. `config/config.yaml` on each laptop

Every laptop uses the same `layout` and `hosts`; only `this_device` and the laptop's own options
differ. This file is not kept in Git. Example with the placeholder addresses:

```yaml
# APU laptop
layout: three-laptops
this_device: apu
hosts:
  rtx3060: 192.168.50.10     # or a Tailscale name
  apu: 192.168.50.11
  rtx5070: 192.168.50.12
cuda: false
tesseract_cmd: 'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

```yaml
# RTX 3060 laptop (Arch)
layout: three-laptops
this_device: rtx3060
hosts:
  rtx3060: 192.168.50.10
  apu: 192.168.50.11
  rtx5070: 192.168.50.12
```

```yaml
# RTX 5070 laptop
layout: three-laptops
this_device: rtx5070
hosts:
  rtx3060: 192.168.50.10
  apu: 192.168.50.11
  rtx5070: 192.168.50.12
cuda: true                   # Whisper on the GPU
```

For two laptops use `layout: two-laptops` and leave out `rtx5070`. Check the result with
`.\run.ps1 -List` (Windows) or `./run.sh --list` (Arch), which prints every service's URL.
**Services read the config when they start**, so restart them after any change.

## 5. Open the firewall

### Windows (RTX 5070 laptop: 8002; APU only if needed)

The installer's firewall box creates an inbound rule called "Look and Ask" for this laptop's ports,
on Private and Domain networks. To do it by hand, in PowerShell **as administrator**:

```powershell
New-NetFirewallRule -DisplayName "Look and Ask" -Direction Inbound -Protocol TCP -LocalPort 8002 -Action Allow -Profile Private,Domain
```

That rule only works when Windows treats the network as **Private**. A new Wi-Fi network or hotspot
starts as Public. Change it in Settings → Network & internet → Wi-Fi (or Ethernet) → the network →
Network profile type → Private. Or as administrator:

```powershell
Get-NetConnectionProfile                                              # shows the name and category
Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
```

**Over Tailscale**, allow the port from Tailscale addresses only, whatever the network profile:

```powershell
New-NetFirewallRule -DisplayName "Look and Ask (Tailscale)" -Direction Inbound -Protocol TCP -LocalPort 8002 -RemoteAddress 100.64.0.0/10 -Action Allow
```

**The "Windows Security Alert" for Python.** The first time a service starts, Windows may ask
whether Python may use the network. If someone pressed Cancel, Windows added a rule that *blocks*
Python, and a block rule beats the allow rule above. Open "Windows Defender Firewall with Advanced
Security" → Inbound Rules, and delete the blocking rules named "Python" or "python.exe". Or list them
first, as administrator:

```powershell
Get-NetFirewallRule -Direction Inbound -Action Block | Where-Object DisplayName -like "*python*"
```

### Arch (RTX 3060 laptop: 8001; 8002 too in two-laptops)

Arch has no firewall until one is installed. Check which one, if any, is active:

```bash
sudo ufw status                    # ufw
sudo firewall-cmd --state          # firewalld
sudo nft list ruleset              # empty output: no firewall, nothing to do
```

Then open the port with whichever one is active:

```bash
sudo ufw allow 8001/tcp
sudo firewall-cmd --add-port=8001/tcp      # until reboot; add --permanent, then --reload, to keep it
```

## 6. Start and check

1. Start the RTX 3060 and RTX 5070 laptops first, so their models load, then the APU laptop:
   `.\run.ps1` on Windows, `./run.sh` on Arch.
2. On **every** laptop, run the check:

   ```
   .venv\Scripts\python -m scripts.check_network        # Windows
   .venv/bin/python -m scripts.check_network            # Arch
   ```

   It tests each service this laptop needs: whether the port answers, the round trip in ms, and the
   usual cause of a failure. On the APU laptop it must end with **Ready**, since that laptop calls
   everyone. On the laptop running LLM and vision it also checks that Ollama runs and has the
   model. Services on other laptops that this laptop never calls are listed, but are not failures.
3. In the web UI on the APU laptop (`http://127.0.0.1:7860`), **Service status → Check services**
   shows the same from the orchestrator's side.
4. Ask one question before the demo, so every model is loaded and the first real question is fast.

## 7. Measure the timings for the report

With all services running, on the APU laptop (or on any laptop, adding `--orchestrator
http://<apu address>:8010`):

```
.venv\Scripts\python -m scripts.timing
```

It sends the 9 sample test cases that have a photo and a recording through `/ask`, 3 rounds each,
after one untimed warm-up request. That takes a few minutes. The results go into
`docs/report/timing-runs.json`, and the summary into
[docs/report/network-timing.md](report/network-timing.md): the median time of OCR, image
description, speech-to-text, the answer and the total. Run it once per layout:

| Layout | Where to run it |
|---|---|
| `single-device` | One laptop with an NVIDIA GPU of 6 GB or more (RTX 3060, RTX 5070, or Sabit's RTX 4050) |
| `two-laptops` | Orchestrator on the APU laptop |
| `three-laptops` | Orchestrator on the APU laptop |

Each new run replaces the earlier one of the same layout and keeps the others, so the report fills
in layout by layout. Commit the two files from the laptop that ran it, or copy `timing-runs.json`
around. For the report:

- **Hardware and network are mixed.** Single-device runs on one laptop's hardware, the others spread
  the work, so a difference comes from both. The per-step columns show where the time goes.
- **The network's share** is roughly the round trip `check_network` reports for ports 8001 and 8002,
  run on the APU laptop. The photo travels once to the RTX 3060 laptop and the recording once to
  the speech-to-text laptop. Large phone photos (several MB) take noticeably longer over Wi-Fi.
- **Note the network used** (hotspot, Ethernet, or Tailscale relayed or direct). It changes the
  numbers.

## Troubleshooting

| What you see | Likely cause | Fix |
|---|---|---|
| `check_network`: "no reply" from **every** other laptop | Not on the same network, or the network keeps laptops apart (campus Wi-Fi) | Same hotspot or switch, or Tailscale (step 2) |
| "no reply" from **one** laptop | That laptop's firewall: port not open, network still Public, or a block rule for Python | Step 5 on that laptop |
| "nothing listens on the port" | That laptop's services are not running, or its config has a different layout or `this_device` | `.\run.ps1 -List` / `./run.sh --list` on that laptop |
| "the name does not resolve" | Tailscale stopped, or a typo in `hosts:` | `tailscale status`; or use the `100.x` address |
| Worked earlier, now "no reply" | An address changed after reconnecting | Step 3 again, fix `hosts:`, restart the APU laptop's services |
| Web UI: "Speech-to-text failed ... Type the question instead" | The orchestrator cannot reach port 8002, or speech-to-text failed | `check_network` on the APU laptop |
| `502` "llm_vision at ... failed" | Ollama stopped or the model is missing on the RTX 3060 laptop | `check_network` there: the "Model server" line says which; `ollama pull gemma3:4b` |
| First question very slow | Models loading | Ask one question first; the orchestrator waits up to 180 s (`timeout_s`) |
| Slow only with phone photos | Several MB per photo over Wi-Fi | Ethernet, a closer hotspot, or smaller photos |
