"""ASM (After-Sales Management & Remote Operations) 第五期业务模块"""


def __getattr__(name: str):
    if name == "asm_router":
        from app.asm.router import router as asm_router

        return asm_router
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["asm_router"]
