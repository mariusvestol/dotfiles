local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if not vim.loop.fs_stat(lazypath) then
  local output = vim.fn.system({
    "git", "clone", "--filter=blob:none", "--branch=v11.17.5",
    "https://github.com/folke/lazy.nvim.git", lazypath,
  })
  if vim.v.shell_error ~= 0 then
    vim.notify("Kunne ikke installere lazy.nvim:\n" .. output, vim.log.levels.ERROR)
    return
  end
end
vim.opt.rtp:prepend(lazypath)

require("lazy").setup({
  spec = {
    { "folke/lazy.nvim", branch = "main", tag = "v11.17.5", pin = true },
    { import = "plugins" },
  },
  rocks = { enabled = false },
  checker = { enabled = false },
  change_detection = { notify = false },
})
