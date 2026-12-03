-- Replace the old per-character rule when reloading this file.
pcall(vim.api.nvim_del_augroup_by_name, "UndoEachCharacter")

-- Group ordinary typing like VS Code: a word, then a space + the next word.
-- Multiple spaces form a separate group from the word that follows.
-- Reference: microsoft/vscode, cursorTypeEditOperations.ts.
local undo_group = vim.api.nvim_create_augroup("UndoTypingGroups", { clear = true })
local previous_edit
local replaying_character = false
local function reset_typing()
  previous_edit = nil
  replaying_character = false
end
vim.api.nvim_create_autocmd({ "InsertEnter", "InsertLeave", "BufEnter" }, {
  group = undo_group,
  callback = reset_typing,
})
vim.api.nvim_create_autocmd("InsertCharPre", {
  group = undo_group,
  callback = function()
    if vim.bo.buftype ~= "" then
      return
    end
    if replaying_character then
      replaying_character = false
      return
    end

    local char = vim.v.char
    local edit = "text"
    if char == " " then
      edit = (previous_edit == "first_space" or previous_edit == "spaces")
          and "spaces" or "first_space"
    end
    local function category(kind)
      return (kind == "first_space" or kind == "spaces") and "space" or kind
    end
    local split = previous_edit ~= nil
        and previous_edit ~= "first_space"
        and category(previous_edit) ~= category(edit)
    previous_edit = edit

    if split then
      -- InsertCharPre cannot edit the buffer: replay this character after
      -- closing the previous undo group, before the next queued key.
      vim.v.char = ""
      replaying_character = true
      local keys = vim.api.nvim_replace_termcodes("<C-g>u" .. char, true, false, true)
      vim.api.nvim_feedkeys(keys, "in", false)
    end
  end,
})

-- Keep consecutive deletions together, separate from typing and line joins.
for _, key in ipairs({ "<BS>", "<C-h>", "<Del>" }) do
  vim.keymap.set("i", key, function()
    if vim.bo.buftype ~= "" then
      return key
    end
    local edit = key == "<Del>" and "delete_right" or "delete_left"
    local column = vim.api.nvim_win_get_cursor(0)[2]
    local joins_line = key == "<Del>" and column >= #vim.api.nvim_get_current_line()
        or key ~= "<Del>" and column == 0
    local split = previous_edit ~= edit or joins_line
    previous_edit = edit
    return (split and "<C-g>u" or "") .. key
  end, { expr = true })
end

vim.keymap.set("i", "<CR>", function()
  previous_edit = "text"
  return "<C-g>u<CR>"
end, { expr = true })
vim.keymap.set("i", "<Tab>", function()
  reset_typing()
  return "<C-g>u<Tab><C-g>u"
end, { expr = true })
