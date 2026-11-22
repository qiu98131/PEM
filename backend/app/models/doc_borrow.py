from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class DocBorrow(BaseModel):
    """
    PLM 图文档借阅台账 (mm_plm_doc_borrow)

    受控图纸借阅/借用登记：仅已发布生效 (RELEASED) 的版本可借阅。
    借阅不转移图纸所有权、不改变版本状态；归还后闭环。
    与“受控发放”并列：发放是部门级定向下发，借阅是个人级临时借用。
    """

    __tablename__ = "mm_plm_doc_borrow"

    borrow_no = Column(String(50), unique=True, index=True, nullable=False, comment="借阅单号 (如 BOR-20261121-AB12CD)")
    document_id = Column(BigInteger, ForeignKey("mm_plm_document.id", ondelete="CASCADE"), nullable=False, index=True, comment="借阅图文档ID")
    doc_revision_id = Column(BigInteger, ForeignKey("mm_plm_document_revision.id", ondelete="SET NULL"), nullable=True, comment="借阅的具体图纸版本ID")
    borrower_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="借阅人用户ID")
    borrower_name = Column(String(50), nullable=True, comment="借阅人姓名")
    borrow_purpose = Column(String(200), nullable=True, comment="借阅用途 (如 车间加工查图、质检比对)")
    expected_return_date = Column(DateTime, nullable=True, comment="预计归还时间")
    borrow_time = Column(DateTime, nullable=False, comment="借阅时间")
    return_time = Column(DateTime, nullable=True, comment="实际归还时间")
    returned_by = Column(String(50), nullable=True, comment="归还经办人姓名")
    status = Column(String(20), default="BORROWED", nullable=False, index=True, comment="状态: BORROWED(借出未还), RETURNED(已归还)")
    notes = Column(Text, nullable=True, comment="备注")

    document = relationship("Document", foreign_keys=[document_id])
    doc_revision = relationship("DocumentRevision", foreign_keys=[doc_revision_id])
    borrower = relationship("User", foreign_keys=[borrower_id])
