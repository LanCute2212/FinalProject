-- Dùng trên CSDL đích với quyền đọc. Chỉ trả về siêu dữ liệu và số tổng hợp.
SET NOCOUNT ON;
-- vitri
select db_name(),compatibility_level,CONVERT(varchar(35),SYSUTCDATETIME(),126) from sys.databases where name=db_name();

-- cot
select t.name,c.name,upper(type_name(c.user_type_id))+case when c.max_length=-1 then '(MAX)' when type_name(c.user_type_id)='nvarchar' then concat('(',c.max_length/2,')') when type_name(c.user_type_id) in ('varchar','char') then concat('(',c.max_length,')') when type_name(c.user_type_id)='datetime2' then concat('(',c.scale,')') else '' end, c.is_nullable,c.is_identity,object_definition(c.default_object_id),c.collation_name from sys.tables t join sys.columns c on c.object_id=t.object_id where t.schema_id=schema_id('dbo') order by t.name,c.column_id;

-- chi_muc
select object_name(i.object_id), i.name,c.name,k.key_ordinal,i.filter_definition,i.is_unique,i.is_primary_key from sys.indexes i join sys.index_columns k on i.index_id=k.index_id and i.object_id=k.object_id join sys.columns c on k.object_id=c.object_id and k.column_id=c.column_id where i.object_id in(select object_id from sys.tables where schema_id=schema_id('dbo')) order by 1,2,4;

-- check
select object_name(parent_object_id),name,definition,is_disabled,is_not_trusted from sys.check_constraints order by 1,2;

-- view
select name,object_definition(object_id) from sys.views where schema_id=schema_id('dbo') order by 1;

-- cot_view
select v.name,c.name, type_name(c.user_type_id),c.max_length from sys.views v join sys.columns c on v.object_id=c.object_id where v.schema_id=schema_id('dbo') order by v.name,c.column_id;

-- fk
select object_name(k.parent_object_id),col_name(k.parent_object_id,k.parent_column_id),object_name(k.referenced_object_id),col_name(k.referenced_object_id,k.referenced_column_id),f.name,f.is_disabled,f.is_not_trusted from sys.foreign_key_columns k join sys.foreign_keys f on k.constraint_object_id=f.object_id order by f.name,k.constraint_column_id;

-- overall
select dataset_name,annotation_status,sentiment_manual,sentiment_source,count(*) from (select * from dbo.training_data union all select * from dbo.test_data)x group by dataset_name,annotation_status,sentiment_manual,sentiment_source order by 1,2,3,4;

-- aspects
select dataset_name,status,sentiment,count(*) from dbo.absa_aspect_labels group by dataset_name,status,sentiment order by 1,2,3;

-- phan_bo
select dataset_name,aspect,sentiment,count(*) from dbo.absa_aspect_labels where status='confirmed' group by dataset_name,aspect,sentiment order by 1,2,3;

-- run
select run_id,runtime_enabled,created_at,json_value(metadata_json,'$.created_at'),json_value(metadata_json,'$.dataset_fingerprint'),model_sha256,lower(convert(varchar(64),hashbytes('SHA2_256',model_bytes),2)) from dbo.absa_model_runs order by created_at;

-- chon
select selected_at,selected_run_id from dbo.absa_model_selections order by 1 desc;

-- bundle
select bundle_id,is_active,published_at,archive_sha256,lower(convert(varchar(64),hashbytes('SHA2_256',archive_bytes),2)) from dbo.sentiment_model_bundles order by 3;

-- review
select platform,count(*),sum(cast(is_spam as int)),sum(cast(is_duplicate as int)),sum(cast(is_valid_for_analysis as int)),sum(case when is_spam=1 and is_duplicate=1 then 1 else 0 end) from dbo.reviews group by platform order by 1;

-- product
select platform,count(*) from dbo.products group by platform order by 1;

-- legacy
IF OBJECT_ID(N'dbo.review_sentiment_predictions',N'U') IS NOT NULL
    SELECT COUNT(*) AS legacy_rows FROM dbo.review_sentiment_predictions;
ELSE SELECT NULL AS legacy_rows;

-- absa
select dataset_name,absa_complete,absa_annotation_status,count(*) from (select * from dbo.absa_training_data union all select * from dbo.absa_test_data)x group by dataset_name,absa_complete,absa_annotation_status order by 1,2;

-- annotation
select dataset_name,count(*),min(annotation_version),max(annotation_version),max(updated_at) from dbo.annotation_samples group by dataset_name order by 1;

-- crawl
select platform,status,count(*),max(started_at),sum(reviews_collected),sum(reviews_upserted) from dbo.crawl_runs group by platform,status order by 1,2;

-- revision
select dataset_name,count(*) from dbo.annotation_dataset_revisions group by dataset_name order by 1;

-- orphans
select count(*) from dbo.review_followups f left join dbo.reviews r on r.platform=f.platform and r.product_id=f.product_id and r.review_id=f.review_id where r.review_id is null;