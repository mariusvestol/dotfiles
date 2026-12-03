return {
  {
    "rebelot/kanagawa.nvim",
    pin = true,
    lazy = false,
    priority = 1000,
    config = function()
      vim.opt.termguicolors = true
      vim.opt.background = "dark"
      require("kanagawa").setup({
        background = { dark = "wave", light = "lotus" },
      })
      vim.cmd("colorscheme kanagawa")
    end,
  },
  {
    "f-person/auto-dark-mode.nvim",
    pin = true,
    lazy = false,
    dependencies = { "rebelot/kanagawa.nvim" },
    opts = { fallback = "dark" },
  },
}
