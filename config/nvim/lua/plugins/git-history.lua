local function toggle_history()
  for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
    local buf = vim.api.nvim_win_get_buf(win)
    if vim.bo[buf].filetype == "floggraph" then
      vim.api.nvim_win_call(win, function()
        vim.fn["flog#floggraph#buf#Close"]()
      end)
      return
    end
  end

  local root = vim.fn.FugitiveWorkTree()
  if root == "" then
    vim.notify("Åpne en fil eller mappe i et Git-repo først.", vim.log.levels.INFO)
    return
  end
  local commits = vim.fn.system({ "git", "-C", root, "rev-list", "--all", "--max-count=1" })
  if vim.v.shell_error ~= 0 or vim.trim(commits) == "" then
    vim.notify("Dette Git-repoet har ingen commits ennå.", vim.log.levels.INFO)
    return
  end

  vim.cmd("stopinsert")
  vim.cmd("botright Flogsplit -all -date=short -max-count=300")
  vim.api.nvim_win_set_height(0, math.max(6, math.floor(vim.o.lines * 0.35)))
end

return {
  {
    "rbong/vim-flog",
    tag = "v3.0.0",
    pin = true,
    cmd = { "Flog", "Flogsplit", "Floggit" },
    dependencies = { { "tpope/vim-fugitive", tag = "v3.7", pin = true } },
    keys = {
      { "<C-l>", toggle_history, mode = { "n", "i" }, desc = "Toggle Git history" },
      { "<leader>gg", toggle_history, desc = "Toggle Git history" },
    },
    init = function()
      vim.g.flog_write_commit_graph = false
      -- Dynamic branch colours require a newer virtcol() than Neovim 0.9 has.
      vim.g.flog_enable_dynamic_branch_hl = false
    end,
    config = function()
      vim.api.nvim_create_autocmd("FileType", {
        group = vim.api.nvim_create_augroup("GitHistoryKeys", { clear = true }),
        pattern = "floggraph",
        callback = function(event)
          vim.keymap.set("n", "q", toggle_history, { buffer = event.buf, desc = "Close Git history" })
        end,
      })
    end,
  },
}
