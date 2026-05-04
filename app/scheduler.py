from .extensions import scheduler
import logging
logger = logging.getLogger(__name__)

def register_jobs(app):
    from .monitor import check_all_due

    @scheduler.task('interval', id='monitor', seconds=30, max_instances=1)
    def run():
        check_all_due(app)

    logger.info('Scheduler registered')
