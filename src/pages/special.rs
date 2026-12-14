use crate::components::loading::Loading;
use crate::components::window::WindowProps;
use yew::prelude::*;

use gloo_net::http::Request;

#[derive(Properties, PartialEq)]
pub struct HTMLLoaderProps {
    pub file_path: String,
}

#[function_component(HtmlLoader)]
pub fn html_loader(props: &HTMLLoaderProps) -> Html {
    let content = use_state(|| None::<String>);
    let file_path = props.file_path.clone();

    {
        let content = content.clone();
        use_effect_with((), move |_| {
            wasm_bindgen_futures::spawn_local(async move {
                if let Ok(response) = Request::get(&file_path).send().await {
                    if let Ok(text) = response.text().await {
                        content.set(Some(text));
                    }
                }
            });
            || ()
        });
    }

    match &*content {
        Some(html_str) => Html::from_html_unchecked(AttrValue::from(html_str.clone())),
        None => html! { <Loading /> },
    }
}

pub fn get_bday_window(file: &str) -> WindowProps {
    let file_path = format!("/text/html/{}", file);
    WindowProps {
        title: AttrValue::from("bday"),
        content: yew::html::ChildrenRenderer::new(vec![html! {
            <HtmlLoader file_path={file_path.to_string()}/>
        }]),
        x: 0.5,
        y: 7.5,
        width: 95.0,
        height: 85.0,
        buffer: 20.0,
        ..Default::default()
    }
}

pub fn get_gift_window(file: &str) -> WindowProps {
    let file_path = format!("/text/html/{}", file);
    WindowProps {
        title: AttrValue::from("gift"),
        content: yew::html::ChildrenRenderer::new(vec![html! {
            <HtmlLoader file_path={file_path.to_string()}/>
        }]),
        x: 30.0,
        y: 20.0,
        width: 55.0,
        height: 70.0,
        buffer: 20.0,
        ..Default::default()
    }
}
