local M = {}

-- Keep diagnostic clicks separate from the optional breakpoint column.
local numbers = "%=%{(&nu || &rnu) && v:virtnum == 0 ? (&rnu && v:relnum != 0 ? v:relnum : (&nu ? v:lnum : 0)) : ''}"
  .. "%{&nu || &rnu ? ' ' : ''}"
local statuscolumn = "%C%@v:lua.NvimDiagnosticClick@%s%T" .. numbers
local debug_statuscolumn = "%C%@v:lua.NvimBreakpointClick@%{%v:lua.NvimBreakpointSign()%}%T"
  .. "%@v:lua.NvimDiagnosticClick@%{%v:lua.NvimDiagnosticSign()%}%T" .. numbers

function M.sign()
  if vim.v.virtnum ~= 0 then return "  " end
  local severity
  for _, diagnostic in ipairs(vim.diagnostic.get(0, { lnum = vim.v.lnum - 1 })) do
    severity = math.min(severity or vim.diagnostic.severity.HINT, diagnostic.severity)
  end
  if not severity then return "  " end
  local name = ({ "Error", "Warn", "Info", "Hint" })[severity]
  return "%#DiagnosticSign" .. name .. "#" .. name:sub(1, 1) .. " %*"
end

function M.click(_, _, button)
  if button ~= "l" then
    return
  end
  local mouse = vim.fn.getmousepos()
  if mouse.winid == 0 or mouse.line == 0 or not vim.api.nvim_win_is_valid(mouse.winid) then
    return
  end
  local buf = vim.api.nvim_win_get_buf(mouse.winid)
  local line = mouse.line - 1
  if #vim.diagnostic.get(buf, { lnum = line }) == 0 then
    return
  end

  vim.api.nvim_set_current_win(mouse.winid)
  vim.api.nvim_win_set_cursor(mouse.winid, { mouse.line, 0 })
  vim.schedule(function()
    if vim.api.nvim_get_current_win() == mouse.winid and vim.api.nvim_win_get_buf(mouse.winid) == buf then
      vim.diagnostic.open_float({
        bufnr = buf,
        scope = "line",
        pos = line,
        focus = false,
        focusable = false,
        close_events = { "CursorMoved", "CursorMovedI", "InsertCharPre", "BufLeave" },
      })
    end
  end)
end

function M.setup()
  vim.diagnostic.config({
    virtual_text = false,
    signs = true,
    underline = true,
    severity_sort = true,
    float = { border = "rounded", source = "if_many", max_width = 80 },
  })
  for severity, letter in pairs({ Error = "E", Warn = "W", Info = "I", Hint = "H" }) do
    local name = "DiagnosticSign" .. severity
    vim.fn.sign_define(name, { text = letter, texthl = name, numhl = "", linehl = "" })
  end
  _G.NvimDiagnosticClick = M.click
  _G.NvimDiagnosticSign = M.sign

  local function configure_window(win)
    local buf = vim.api.nvim_win_get_buf(win)
    if vim.bo[buf].buftype == "" and vim.api.nvim_win_get_config(win).relative == "" then
      vim.wo[win].signcolumn = "yes:1"
      vim.wo[win].statuscolumn = require("config.debugger").active() and debug_statuscolumn or statuscolumn
    end
  end
  vim.api.nvim_create_autocmd({ "WinEnter", "BufWinEnter" }, {
    group = vim.api.nvim_create_augroup("ClickableDiagnostics", { clear = true }),
    callback = function() configure_window(vim.api.nvim_get_current_win()) end,
  })
  vim.api.nvim_create_autocmd("User", {
    group = "ClickableDiagnostics",
    pattern = { "TermdebugStartPost", "TermdebugStopPost" },
    callback = function()
      for _, win in ipairs(vim.api.nvim_list_wins()) do configure_window(win) end
      vim.cmd("redraw!")
    end,
  })
  for _, win in ipairs(vim.api.nvim_list_wins()) do
    configure_window(win)
  end
end

return M
