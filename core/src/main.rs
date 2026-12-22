use axum::{
    extract::{Path, Query, State},
    http::StatusCode,
    routing::get,
    Json, Router,
};
use serde::Deserialize;
use serde_json::Value;
use sqlx::{postgres::PgPoolOptions, PgPool};
use std::net::Ipv4Addr;

type Response = Result<Json<Value>, StatusCode>;
const PAGE: usize = 50;

#[derive(Default, Deserialize)]
#[serde(deny_unknown_fields)]
struct Filters {
    kind: Option<String>,
    level: Option<String>,
    part: Option<String>,
    after: Option<String>,
}

fn valid_key(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 256
        && s.split('/').all(|part| {
            !matches!(part, "" | "." | "..")
                && part.bytes().all(|c| c.is_ascii_alphanumeric() || b"-_.".contains(&c))
        })
}

fn unavailable(_: sqlx::Error) -> StatusCode {
    StatusCode::SERVICE_UNAVAILABLE
}

async fn items(State(pool): State<PgPool>, Query(f): Query<Filters>) -> Response {
    if [&f.kind, &f.part, &f.after].into_iter().flatten().any(|s| !valid_key(s))
        || !matches!(f.level.as_deref(), None | Some("world" | "project" | "open-science"))
    {
        return Err(StatusCode::BAD_REQUEST);
    }
    let mut rows: Vec<Value> = sqlx::query_scalar(
        "SELECT jsonb_build_object('id',i.id,'kind',i.kind,'level',i.level,
                 'status',i.status,'title',t.title,'summary',t.summary)
         FROM v2.item i JOIN v2.item_text t ON t.item_id=i.id AND t.lang='en'
         WHERE ($1::text IS NULL OR i.kind=$1) AND ($2::text IS NULL OR i.level=$2)
           AND ($3::text IS NULL OR EXISTS (
             SELECT FROM v2.link l WHERE l.source=i.id AND l.target=$3
               AND l.relation IN ('part-of','addresses','works-on','asked-about',
                                  'asks-about','reports-on','serves')))
           AND i.id > $4
         ORDER BY i.id LIMIT $5",
    )
    .bind(f.kind)
    .bind(f.level)
    .bind(f.part)
    .bind(f.after.unwrap_or_default())
    .bind((PAGE + 1) as i64)
    .fetch_all(&pool)
    .await
    .map_err(unavailable)?;
    let next = if rows.len() > PAGE {
        rows.pop();
        rows[PAGE - 1]["id"].clone()
    } else {
        Value::Null
    };
    Ok(Json(serde_json::json!({"rows":rows,"next":next})))
}

async fn item(State(pool): State<PgPool>, Path(id): Path<String>) -> Response {
    if !valid_key(&id) {
        return Err(StatusCode::BAD_REQUEST);
    }
    // A single statement gives text, both directions of links and history one MVCC snapshot.
    let row: Value = sqlx::query_scalar(include_str!("item.sql"))
        .bind(id)
        .fetch_optional(&pool)
        .await
        .map_err(unavailable)?
        .ok_or(StatusCode::NOT_FOUND)?;
    for version in row["versions"].as_array().ok_or(StatusCode::INTERNAL_SERVER_ERROR)? {
        let oid = version["commit"].as_str().ok_or(StatusCode::INTERNAL_SERVER_ERROR)?;
        git_id(oid)?;
    }
    Ok(Json(row))
}

fn git_id(oid: &str) -> Result<gix::ObjectId, StatusCode> {
    gix::ObjectId::from_hex(oid.as_bytes()).map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)
}

async fn person(State(pool): State<PgPool>, Path(id): Path<String>) -> Response {
    if !valid_key(&id) || id.contains('/') {
        return Err(StatusCode::BAD_REQUEST);
    }
    sqlx::query_scalar::<_, Value>(
        "SELECT jsonb_build_object('id',id,'kind',kind,'display_name',display_name,'model',model)
         FROM v2.person WHERE id=$1",
    )
    .bind(id)
    .fetch_optional(&pool)
    .await
    .map_err(unavailable)?
    .map(Json)
    .ok_or(StatusCode::NOT_FOUND)
}

fn app(pool: PgPool) -> Router {
    Router::new()
        .route("/v2/items", get(items))
        .route("/v2/items/{*id}", get(item))
        .route("/v2/people/{id}", get(person))
        .with_state(pool)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let pool = PgPoolOptions::new()
        .max_connections(4)
        .after_connect(|conn, _| Box::pin(async move {
            let restricted: bool = sqlx::query_scalar(
                "SELECT pg_has_role(current_user,'osos_v2_reader','USAGE')
                    AND bool_and(row_security_active(oid))
                 FROM pg_catalog.pg_class WHERE relnamespace='v2'::regnamespace AND relkind='r'",
            )
            .fetch_one(&mut *conn)
            .await?;
            if !restricted {
                return Err(sqlx::Error::Protocol("need a non-owner v2 reader with RLS".into()));
            }
            sqlx::query("SET default_transaction_read_only = on").execute(conn).await?;
            Ok(())
        }))
        .connect(&std::env::var("V2_DATABASE_URL")?)
        .await?;
    let port = std::env::var("V2_PORT").unwrap_or_else(|_| "8182".into()).parse::<u16>()?;
    let listener = tokio::net::TcpListener::bind((Ipv4Addr::LOCALHOST, port)).await?;
    println!("{}", listener.local_addr()?);
    axum::serve(listener, app(pool)).await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::{body::Body, http::Request};
    use tower::ServiceExt;

    #[test]
    fn scoped_ids_and_git_tags() {
        assert!(valid_key("osos/I-003"));
        assert!(!valid_key("paper/../secret"));
        assert!(git_id("0123456789abcdef0123456789abcdef01234567").is_ok());
        assert!(git_id("HEAD").is_err());
    }

    #[tokio::test]
    async fn reject_before_connecting() {
        let router = app(PgPool::connect_lazy("postgres://localhost/unused").unwrap());
        for (method, path, status) in [
            ("GET", "/v2/items?level=internal", 400),
            ("GET", "/v2/items?private=yes", 400),
            ("GET", "/v2/items/bad%20id", 400),
            ("GET", "/v2/people/a%2Fb", 400),
            ("POST", "/v2/items", 405),
            ("GET", "/v2/reviews", 404),
        ] {
            let req = Request::builder().method(method).uri(path).body(Body::empty()).unwrap();
            let response = router.clone().oneshot(req).await.unwrap();
            assert_eq!(response.status().as_u16(), status);
        }
    }
}
