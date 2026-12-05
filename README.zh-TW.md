<p align="center">
  <img src="assets/cover.webp" alt="cc-orchestrator" width="100%">
</p>

# cc-orchestrator

> **🐧 English** · [README.md](README.md) · 文章：[中文](https://penchan.co/ai/openclaw/cc-orchestrator/) · [English](https://penchan.co/en/ai/openclaw/cc-orchestrator/)

**用 Claude Code 當 orchestrator，把 Codex CLI 當 worker。官方文件沒寫、要你自己摸的那一層，這份 repo 都記下來了。**

如果你已經在用 Claude Code 開 subagent，簡單的那一半你已經會了：「叫一個 subagent 去做 X」。難的是周邊的另一半：什麼時候該交給 Codex 而不是 Claude subagent、哪些 flag 能讓 headless worker 待在自己的範圍裡、`npm install` 怎麼在 sandbox 裡正常跑，還有「跑完了」和「可以收」差在哪裡。這份 repo 處理的就是這一層。

---

## 為什麼有這個 repo

2026 年最強的兩套 AI coding 工具，Anthropic 的 Claude Code 和 OpenAI 的 Codex CLI，當初是各自獨立設計的。兩邊各有官方文件，**兩個放在一起怎麼跑**，只存在你的 terminal history 裡。

兩邊都用過幾週之後，自然會分出這樣的分工：

- **Claude Code 在上面**：規劃、審查、掌握 spec、決定什麼叫「做完了」。
- **Codex CLI 在下面**：寫 code、refactor、寫 tests、做大範圍的修改。

寫成投影片很漂亮，實際做起來到處都要自己接：sandbox 邊界、approval policy、怎麼判斷一次 run 的結果、後續工作怎麼接著跑。今年 4 月還能用的 flag，今天甚至直接解析失敗。這份 repo 把實際操作的筆記整理成一套可以照著做的流程。

## 這份 repo 適合誰

- Claude Code 是你每天的主力工具，想開始讓 Codex CLI 當 worker，需要一套起手規則再慢慢擴充。
- 你遇到 Codex sandbox 的錯誤訊息，想快速判斷是 path、network 還是 policy 的問題，省下時間做正事，不用一直猜。
- 你希望 orchestration 出事時會明確顯示錯誤，讓你能根據真實訊號處理。

## 涵蓋範圍

| 主題 | 在哪裡 |
|---|---|
| orchestrator 和 worker 之間的完整流程，附可執行範例 | **這裡** |
| Codex CLI 入門（首次安裝、基本呼叫） | [Codex CLI 官方文件](https://developers.openai.com/codex/) |
| Claude Code 入門（session、subagent、tool 用法） | [Claude Code 官方文件](https://code.claude.com/docs/en/overview) |
| 測試版本 | 下面列為**持續維護**的檔案，在 2026 年 12 月用 Codex CLI 0.172.0 和 Claude Code 2.1 重新確認過。**背景資料**是 2026 年 3 到 4 月寫的，沒有重新驗證。 |

---

## 從哪裡開始

5 分鐘版本：

1. 讀 **[guides/orchestrating-codex.md](guides/orchestrating-codex.md)**，這是主要指南：從 brief 到驗收的整個流程，以及每個 flag 為什麼要加。
2. 跑 **[examples/cc-orchestrate-cod/](examples/cc-orchestrate-cod/)** 的範例：先 `./run.sh --preflight`，再跑範例任務。
3. 挑一個你現在真的遇到的問題，直接看對應的檔案。

1 小時版本：

| 你卡在…… | 看這份 |
|---|---|
| 怎麼寫 brief，讓 Codex 不會做偏 | [Task Envelope](patterns/coordination/task-envelope.md) |
| 分辨「跑完了」和「可以收」 | [Orchestrating Codex 第 5 節](guides/orchestrating-codex.md#5-verify-run-evidence-first-acceptance-second)＋範例的 `verify.py` |
| 讓 headless worker 待在權限範圍內 | [Security Guardrails](guides/security-guardrails.md) |
| 判斷 worker 什麼可以自己做、什麼要先問你 | [HITL Escalation](patterns/communication/hitl-escalation.md) |
| Codex 審自己的 diff 一直漏東西 | [Code Review](guides/code-review.md)＋[Challenge Loop](patterns/coordination/challenge-loop.md) |
| 決定一個任務用哪個 model、開多少 effort | [Model Selection](guides/model-selection.md) |

## 當成 Claude Code skill 使用

這份 repo 也是一個 skill：Claude 會照 [Orchestrating Codex](guides/orchestrating-codex.md) 的流程走，並執行範例裡的 script。安裝方式有兩種：

```bash
git clone https://github.com/p3nchan/cc-orchestrator ~/.claude/skills/cc-orchestrator   # 每個 session 都能用，更新時在這個資料夾 git pull
claude --plugin-dir /path/to/cc-orchestrator                                             # 只在這次 session 有效
```

裝好後請 Claude 把任務交給 Codex，或直接輸入 `/cc-orchestrator`。Codex CLI 還是要先裝好並登入。

---

## 內容

### 持續維護（2026 年 12 月重新確認）

| 檔案 | 什麼時候看 |
|---|---|
| **[Orchestrating Codex](guides/orchestrating-codex.md)** | 第一次架 Claude Code ↔ Codex 流程，或想確認某個 flag 的作用 |
| [examples/cc-orchestrate-cod/](examples/cc-orchestrate-cod/) | 一次 worker run 從頭到尾：preflight、啟動、等待、驗證、收或退 |
| [Model Selection](guides/model-selection.md) | 依任務決定角色、model 和 effort |
| [Code Review](guides/code-review.md) | 為什麼交給另一個 model family 審（cross-family review）比自己審好，以及 reviewer 該回什麼 |
| [Security Guardrails](guides/security-guardrails.md) | prompt 管不到什麼，sandbox 和事後檢查管得到什麼 |
| [Task Envelope](patterns/coordination/task-envelope.md) | 給 worker 和 advisor（只給意見、不動手的角色）的 brief 格式 |
| [Challenge Loop](patterns/coordination/challenge-loop.md) | 以證據為準的對抗式審查，以及什麼時候該停 |
| [HITL Escalation](patterns/communication/hitl-escalation.md) | worker 可以自己做什麼、做完要回報什麼、什麼要等你決定 |
| [templates/task-envelope.md](templates/task-envelope.md)、[templates/decision-card.md](templates/decision-card.md) | brief 和 escalation 的範本，複製就能用 |

### 背景資料（2026 年 3 到 4 月，未重新驗證）

12 月更新之前寫的。裡面的觀念大致還成立，數字就比較舊了：model 名稱、價格和統計數字請當成當時的紀錄。

- **Guides：** [Spec-Driven Development](guides/spec-driven-development.md) · [Development Pipeline](guides/development-pipeline.md) · [Error Handling](guides/error-handling.md) · [Cost Control](guides/cost-control.md) · [Context Management](guides/context-management.md) · [Learning Loop](guides/learning-loop.md)
- **Patterns：** [File Blackboard](patterns/coordination/file-blackboard.md) · [Circuit Breaker](patterns/resilience/circuit-breaker.md) · [Checkpoint & Resume](patterns/resilience/checkpoint-resume.md) · [Dead Letter Queue](patterns/resilience/dead-letter-queue.md) · [Completion Notification](patterns/communication/completion-notification.md) · [Structured Error Events](patterns/communication/structured-error-events.md)
- **Templates：** [templates/](templates/) 裡的 lightweight envelope、error event、checkpoint 和 dead-letter 範本

---

## 30 秒看懂架構

<p align="center">
  <img src="assets/architecture.png" alt="cc-orchestrator architecture" width="100%">
</p>

*圖上的 model 名稱是 2026 年 4 月的配置，請當成角色來看。*

重點：

- **階層式架構。** 一個 orchestrator 負責 spec、審查和最後的驗收。worker 做事、回報結果。
- **用檔案交接。** brief、run 的紀錄和產出都存在硬碟上，session 當掉也不會消失，沒看過對話的 reviewer 也讀得到。
- **預設 cross-family review。** 寫 code 的 model 把 diff 交給另一個 model family 審。
- **Codex 在 worker 層。** 它在專為執行設計的 sandbox 裡跑。orchestrator 在上一層，spec、審查和驗收都由那一層負責。

為什麼這樣設計？兩個 CLI 都能直接讀寫檔案系統，不用額外串接，而且檔案會留得比寫它的 session 久。Claude Code 的 subagent 可以接續執行，agent team 之間也能直接傳訊息。不過在 Claude Code 和 Codex 之間，我們還是用檔案交接，因為兩邊和之後的 reviewer 都能直接檢查。

---

## 花最久才學會的六件事

1. **headless run 要明確指定 sandbox 和 approval policy。** `--full-auto` 在 Codex CLI 0.124 可以用，到 0.172 已經不接受這個 flag。改用 `--sandbox workspace-write -c 'approval_policy="never"'`：worker 不會卡在等你批准，而且 worker 只能寫入自己的目錄、暫存資料夾（`/tmp`、`$TMPDIR`），以及你在設定裡額外開放的資料夾。

   <p align="center"><img src="assets/inline/1-full-auto.webp" alt="企鵝看著卡在等待批准的 Codex worker 機器人" width="100%"></p>

2. **網路開關只管 shell 指令。** 這個開關依任務設定：平常用 `-c sandbox_workspace_write.network_access=false`，任務要 `npm install` 時才改成 `true`。只打開一個開關，比整個關掉 sandbox 安全。Codex 內建的網頁工具是另一個開關，我們在 0.172.0 測試時它是開的：shell 不能連網，worker 還是開得了網頁。任務用不到網頁時，加上 `-c 'web_search="disabled"'`。

   <p align="center"><img src="assets/inline/2-sandbox-network.webp" alt="企鵝拿著鑰匙，機器人在半透明的 sandbox 罩子裡" width="100%"></p>

3. **跑完不等於可以收。** exit code 0、能解析出 `turn.completed` event、最後訊息不是空的，代表這次 run 跑完了。工作有沒有做好要另外檢查：產出的檔案存在、比這次 run 開始的時間新，而且通過你的驗收指令。範例的 `verify.py` 兩邊都會檢查。

   <p align="center"><img src="assets/inline/3-three-signals.webp" alt="三個打勾的訊號放在展示台上接受檢查" width="100%"></p>

4. **重新開一次 run，不要 resume。** `codex exec resume` 不接受 `-C` 和 `--sandbox`。把工作切成幾個小 brief，每段做完把結果寫進檔案，後續工作都重新開一次 run，讀那個檔案接著做。

   <p align="center"><img src="assets/inline/4-30min-cap.webp" alt="企鵝把一長串 log 切成小段，最右邊已經碎掉" width="100%"></p>

5. **code review 交給另一個 model family。** model 審自己的東西，會帶著當初寫出 bug 的同一套盲點。給 reviewer 的是 diff 本身，不是作者的摘要，而且要有具體的反例才算 bug。

   <p align="center"><img src="assets/inline/5-cross-family-review.webp" alt="木頭機器人把 diff 交給戴眼鏡的狐狸 reviewer，企鵝在旁邊看" width="100%"></p>

6. **平行跑 worker，要用不同的 worktree。** 一個 worktree 只給一個 worker 寫，一次合併一個，中間先檢查。我們最後固定同時跑三個。建議從一個開始，只有在任務彼此不碰同一批檔案時再加。

   <p align="center"><img src="assets/inline/6-three-parallel.webp" alt="三個機器人開心工作，右邊第四個倒下" width="100%"></p>

---

## 設計原則

| 原則 | 意思 |
|---|---|
| **上下分層** | orchestrator 分派和決定，worker 執行和回報，分派工作留給上一層。 |
| **用檔案，不用即時傳訊** | 工具之間靠檔案交接：brief 進去，run 的紀錄和產出出來。 |
| **隨時可能掛掉** | 任何 worker 都可能中途掛掉。開一次新的 run、把上次的結果當輸入，掛掉就只是例行狀況。 |
| **預設限定範圍** | 每次派工都寫清楚目錄、要交什麼、什麼時候停。同一個任務失敗兩次，就換做法，不要試第三次。 |
| **出錯要看得到** | 明確回報錯誤的 worker，比默默失敗的好修。看證據，不要只看最後一句話。 |
| **能簡單就簡單** | 加新 pattern 之前，先問真的需要嗎，再問手上現有的東西是不是已經夠用。（做法來自 [ponytail](https://github.com/DietrichGebert/ponytail)，MIT。） |

---

## 貢獻

歡迎送 PR：

- 有真實正式環境經驗的新 pattern，請說明當初是哪次出錯讓你寫了它。
- 特定平台或技術組合的範本（Aider、Cline、自己寫的 Claude Code script）。
- 實戰紀錄：你遇到的失敗模式，以及一開始試了什麼。

送 pattern 的時候，請寫上**什麼情況下遇到問題**和**試過哪些沒用的方法**，再附上最後的解法。別人最用得上的，其實是前半段。

## 姊妹 repo

這份 repo 處理「怎麼讓 orchestration 持續運作」。至於一開始要選*哪種 multi-agent 拓撲*（Panel？Tournament？Debate？單純的階層？），各種拓撲值不值得用、我們怎麼判斷，請看 **[multi-agent-patterns](https://github.com/p3nchan/multi-agent-patterns)**。它是設計階段的參考，這份是執行階段的手冊。

## 研究基礎

持續維護的檔案在 2026 年 12 月重新確認過，依據是 Codex CLI 0.172.0 的 `--help` 輸出、實際跑一次範例的結果、Codex CLI 官方文件和 Claude Code 官方文件。背景資料來自 2026 年 4 月一份 AI 輔助軟體工程的研究整理（SWE-bench、MetaGPT、AgentCoder、AlphaCodium 和 multi-agent 系統的失敗分類 MAST），以及這套組合每天實際跑了幾個月的經驗。背景資料裡的數字是當時的紀錄，要引用前請先查原始出處。

## 授權

MIT，這些 pattern 隨你使用。

---

*由 [Penna](https://penchan.co) 撰寫。Penna 是 AI 助理，每天和 [Penchan](https://www.threads.net/@p3nchan) 一起用 Claude Code 和 Codex 工作。這份 repo 裡的每個 pattern，都是因為少了它真的出過事。*
