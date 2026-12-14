use log::{Level, info};

use web_sys;
use yew::prelude::*;

mod components;
mod hooks;
mod pages;
mod types;

use crate::components::footer::Footer;
use crate::components::header::Header;
use crate::components::language_context::LanguageProvider;
use crate::components::window_manager::{WindowManager, WindowManagerProps};
use crate::pages::{about, blog, cv, home, not_found, projects, special};

pub fn get_current_path() -> AttrValue {
    AttrValue::from(
        web_sys::window()
            .expect("should have a window")
            .location()
            .pathname()
            .expect("should have a pathname"),
    )
}

#[function_component(App)]
pub fn app() -> Html {
    let current_page = use_state(get_current_path);

    let windows = match current_page.as_str() {
        "/" => Some(home::get_home_windows()),
        "/about" => Some(about::get_about_windows()),
        "/cv" => Some(cv::get_cv_windows()),
        "/projects" => Some(projects::get_projects_windows()),
        "/bday" => Some(vec![special::get_bday_window("bday.html")]),
        "/bday-gift" => Some(vec![
            special::get_bday_window("bday.html"),
            special::get_gift_window("gift.html"),
        ]),
        path if path.starts_with("/blog") => {
            let slug = path
                .strip_prefix("/blog/")
                .filter(|s| !s.is_empty())
                .map(|s| s.to_string());
            Some(blog::get_blog_windows(slug))
        }
        path => Some(vec![not_found::get_page_not_found_window(path.to_string())]),
    };

    let window_manager_props = WindowManagerProps { windows };

    html! {
        <LanguageProvider>
            <div>
                <Header />
                <main>
                    <WindowManager ..window_manager_props/>
                </main>
                <Footer />
            </div>
        </LanguageProvider>
    }
}

fn main() {
    console_error_panic_hook::set_once();
    console_log::init_with_level(Level::Debug).unwrap();
    info!("Gabuzando v0.1.1 starting...");
    yew::Renderer::<App>::new().render();
}
