from app.services.doc_cad_service import DocCadServiceMixin
from app.services.doc_package_service import DocPackageServiceMixin
from app.services.doc_stage_service import DocStageServiceMixin
from app.services.doc_workflow_service import DocWorkflowServiceMixin


class DocumentService(
    DocCadServiceMixin,
    DocWorkflowServiceMixin,
    DocStageServiceMixin,
    DocPackageServiceMixin,
):
    """
    PLM 图文档一等公民对象业务服务层统一门面 (Facade)：
    聚合 CAD 校验、会签审批流、三阶段工程生命周期、成套技术资料包发放四大领域服务。
    """

    pass
