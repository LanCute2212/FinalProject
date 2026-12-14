-- Chỉ đọc. Chọn đúng cơ sở dữ liệu cần đối chiếu ở đầu phiên.
-- Bản kiểm tra có đầy đủ các bảng nghiệp vụ và bảng mô hình.
SELECT DB_NAME() AS database_name,SERVERPROPERTY('ProductVersion') AS server_version;
SET NOCOUNT ON;
select name from sys.tables;
select t.name,c.name,upper(type_name(c.user_type_id))+case when c.max_length=-1 then '(MAX)' when type_name(c.user_type_id)='nvarchar' then concat('(',c.max_length/2,')') when type_name(c.user_type_id)='char' then concat('(',c.max_length,')') when type_name(c.user_type_id)='datetime2' then concat('(',c.scale,')') else '' end, c.is_nullable,c.is_identity,object_definition(c.default_object_id),c.collation_name from sys.tables t join sys.columns c on c.object_id=t.object_id order by t.name,c.column_id;
select object_name(i.object_id), i.name,c.name,k.key_ordinal,i.filter_definition,k.is_descending_key from sys.indexes i join sys.index_columns k on i.index_id=k.index_id and i.object_id=k.object_id join sys.columns c on k.object_id=c.object_id and k.column_id=c.column_id where object_name(i.object_id) in(select name from sys.tables) order by 1,2,4;
select object_name(parent_object_id),name, definition from sys.check_constraints;
select name,object_definition(object_id) from sys.views;
select object_name(parent_object_id),col_name(parent_object_id,parent_column_id),object_name(referenced_object_id),col_name(referenced_object_id,referenced_column_id) from sys.foreign_key_columns;
select dataset_name,annotation_status,sentiment_manual,count(*) from (select * from training_data union all select * from test_data)x group by dataset_name,annotation_status,sentiment_manual;
select dataset_name, status,sentiment,count(*) from absa_aspect_labels group by dataset_name,status,sentiment;
select run_id,runtime_enabled,created_at,convert(varchar(64),hashbytes('SHA2_256',model_bytes),2) as sha256 from absa_model_runs;
select selected_at,selected_run_id from absa_model_selections order by 1 desc;
select bundle_id,is_active,published_at,convert(varchar(64),hashbytes('SHA2_256',archive_bytes),2) as sha256 from sentiment_model_bundles;
select platform,count(*) from reviews group by platform;
select platform,count(*) from products group by platform;
if object_id('dbo.review_sentiment_predictions','U') is not null select count(*) as outside_scope_rows from dbo.review_sentiment_predictions;
select dataset_name,absa_complete,absa_annotation_status,count(*) from (select * from absa_training_data union all select * from absa_test_data)x group by dataset_name,absa_complete,absa_annotation_status;
-- Bổ sung số dòng và các phép kiểm theo trạng thái.
SELECT platform,COUNT_BIG(*) AS n,SUM(CAST(is_valid_for_analysis AS int)) AS valid_n,
       SUM(CAST(is_spam AS int)) AS spam_n,SUM(CAST(is_duplicate AS int)) AS duplicate_n,
       SUM(CASE WHEN is_spam=1 AND is_duplicate=1 THEN 1 ELSE 0 END) AS intersection_n
FROM dbo.reviews GROUP BY platform;
SELECT first_seen_run_id,platform,COUNT_BIG(*) AS n FROM dbo.reviews GROUP BY first_seen_run_id,platform;
SELECT run_id,started_at,completed_at,platform,status,requested_reviews,reviews_collected,reviews_upserted
FROM dbo.crawl_runs ORDER BY started_at;
SELECT dataset_name,annotation_version,COUNT_BIG(*) AS n FROM dbo.annotation_samples GROUP BY dataset_name,annotation_version;
SELECT dataset_name,aspect,status,sentiment,COUNT_BIG(*) AS cells FROM dbo.absa_aspect_labels GROUP BY dataset_name,aspect,status,sentiment;
SELECT selected_at,previous_run_id,selected_run_id FROM dbo.absa_model_selections ORDER BY selected_at;
SELECT dataset_name,absa_label_source,absa_annotator_id,absa_guideline_version,COUNT_BIG(*) AS n FROM
(SELECT * FROM dbo.absa_training_data UNION ALL SELECT * FROM dbo.absa_test_data) v
GROUP BY dataset_name,absa_label_source,absa_annotator_id,absa_guideline_version;
